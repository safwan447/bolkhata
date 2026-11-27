import difflib
import re
from typing import Optional

from .schemas import IntentType, ParseResponse

ONES = {
    "ek": 1,
    "one": 1,
    "do": 2,
    "two": 2,
    "teen": 3,
    "three": 3,
    "char": 4,
    "chaar": 4,
    "four": 4,
    "paanch": 5,
    "panch": 5,
    "five": 5,
    "chhe": 6,
    "che": 6,
    "six": 6,
    "saat": 7,
    "seven": 7,
    "aath": 8,
    "eight": 8,
    "nau": 9,
    "nine": 9,
}

TEENS_AND_TENS = {
    "das": 10,
    "ten": 10,
    "gyarah": 11,
    "barah": 12,
    "terah": 13,
    "chaudah": 14,
    "pandrah": 15,
    "solah": 16,
    "satrah": 17,
    "atharah": 18,
    "unnis": 19,
    "bees": 20,
    "twenty": 20,
    "pachees": 25,
    "pachis": 25,
    "tees": 30,
    "thirty": 30,
    "paintees": 35,
    "chalis": 40,
    "chaalis": 40,
    "forty": 40,
    "pachas": 50,
    "pachaas": 50,
    "fifty": 50,
    "saath": 60,
    "sixty": 60,
    "sattar": 70,
    "seventy": 70,
    "pachattar": 75,
    "assi": 80,
    "eighty": 80,
    "nabbe": 90,
    "ninety": 90,
}

SPECIAL_FRACTIONS = {
    "dedh sau": 150,
    "dhai sau": 250,
    "sadhe teen sau": 350,
    "sadhe char sau": 450,
    "sadhe paanch sau": 550,
    "dedh hazaar": 1500,
    "dhai hazaar": 2500,
}

HONORIFICS = {"bhaiya", "bhai", "anna", "ji", "uncle", "aunty", "sir", "madam", "sahab"}

STOP_WORDS = {
    "ne", "ka", "ki", "ke", "ko", "se", "mein", "me", "par", "pe",
    "udhaar", "udhar", "jama", "rupaye", "rupees", "rs", "inr", "kaam",
    "saman", "saaman", "liya", "liye", "diya", "diye", "de", "kar",
    "kitna", "kitne", "baaki", "baki", "hisab", "hisaab", "hai", "hain",
    "batao", "bata", "likho", "likh", "do", "add", "credit", "payment",
    "paid", "took", "balance", "for", "from", "to", "aaj", "abhi",
}

CONFIRM_WORDS = {"haan", "han", "ha", "yes", "sahi", "sahi hai", "theek hai", "thik hai", "ok", "okay", "confirm"}
CANCEL_WORDS = {"nahi", "nahin", "no", "cancel", "galat", "mat", "ruko", "hatao"}

PAYMENT_MARKERS = {"diye", "diya", "jama", "paid", "returned", "wapas", "vaapas", "vasool", "de gaya", "de gayi"}
BALANCE_MARKERS = {"kitna", "kitne", "baaki", "baki", "hisab", "hisaab", "balance", "total", "batao"}
CREDIT_MARKERS = {"udhaar", "udhar", "liya", "liye", "saman", "saaman", "credit", "took", "khata", "likho"}


def extract_amount(text: str) -> Optional[int]:
    cleaned = re.sub(r"[₹,]", " ", text.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # 1. Explicit digits first (e.g., "250", "1500")
    digit_match = re.search(r"\b(\d{1,6})\b", cleaned)
    if digit_match:
        return int(digit_match.group(1))

    # 2. Special Indian colloquial fractions ("dedh sau", "dhai sau")
    for phrase, val in SPECIAL_FRACTIONS.items():
        if phrase in cleaned:
            return val

    # 3. Spoken Hindi/English compound numerals ("do sau pachas", "paanch sau", "ek hazaar do sau")
    tokens = re.findall(r"[a-z]+", cleaned)
    total = 0
    current = 0
    matched_any = False

    for tok in tokens:
        if tok in ONES:
            current += ONES[tok]
            matched_any = True
        elif tok in TEENS_AND_TENS:
            current += TEENS_AND_TENS[tok]
            matched_any = True
        elif tok in {"sau", "hundred"}:
            current = (current if current > 0 else 1) * 100
            matched_any = True
        elif tok in {"hazaar", "hazar", "thousand"}:
            total += (current if current > 0 else 1) * 1000
            current = 0
            matched_any = True

    result = total + current
    return result if (matched_any and result > 0) else None


def extract_customer_name(text: str, existing_customers: list[dict]) -> tuple[Optional[str], Optional[int], list[str]]:
    cleaned = re.sub(r"[^a-zA-Z\s]", " ", text)
    raw_tokens = [t for t in cleaned.split() if len(t) > 1]

    number_vocab = set(ONES) | set(TEENS_AND_TENS) | {"sau", "hundred", "hazaar", "hazar", "thousand", "dedh", "dhai", "sadhe"}
    candidate_tokens = [
        t for t in raw_tokens
        if t.lower() not in STOP_WORDS
        and t.lower() not in HONORIFICS
        and t.lower() not in number_vocab
    ]

    if not candidate_tokens:
        return None, None, []

    raw_name = candidate_tokens[0].capitalize()

    prefix_matches = [
        c for c in existing_customers
        if c["name"].lower().startswith(raw_name.lower()) or raw_name.lower() in c["name"].lower().split()
    ]
    if len(prefix_matches) == 1:
        return prefix_matches[0]["name"], prefix_matches[0]["id"], []
    if len(prefix_matches) > 1:
        return raw_name, None, [c["name"] for c in prefix_matches]

    known_names = [c["name"] for c in existing_customers]
    close = difflib.get_close_matches(raw_name, known_names, n=2, cutoff=0.72)
    if len(close) == 1:
        matched = next(c for c in existing_customers if c["name"] == close[0])
        return matched["name"], matched["id"], []
    if len(close) > 1:
        return raw_name, None, close

    return raw_name, None, []


def parse_utterance(transcript: str, existing_customers: list[dict]) -> ParseResponse:
    text = transcript.strip()
    lower = re.sub(r"[?.!,]", "", text.lower()).strip()

    if lower in CONFIRM_WORDS:
        return ParseResponse(
            intent="CONFIRM",
            confidence=0.98,
            spoken_reply="Entry confirm kar di gayi hai.",
            raw_transcript=text,
        )

    if lower in CANCEL_WORDS:
        return ParseResponse(
            intent="CANCEL",
            confidence=0.98,
            spoken_reply="Theek hai, entry cancel kar di.",
            raw_transcript=text,
        )

    words = set(re.findall(r"[a-z]+", lower))
    amount = extract_amount(lower)
    customer_name, matched_id, ambiguous_names = extract_customer_name(text, existing_customers)

    intent: IntentType = "UNKNOWN"
    if words & BALANCE_MARKERS:
        intent = "CHECK_BALANCE"
    elif words & PAYMENT_MARKERS:
        intent = "ADD_PAYMENT"
    elif (words & CREDIT_MARKERS) or (customer_name and amount):
        intent = "ADD_CREDIT"

    if ambiguous_names:
        options = " ya ".join(ambiguous_names[:2])
        return ParseResponse(
            intent=intent,
            customer_name=customer_name,
            amount=amount,
            confidence=0.65,
            spoken_reply=f"Kaunse {customer_name}? {options}?",
            clarification_needed=True,
            raw_transcript=text,
        )

    if intent == "CHECK_BALANCE":
        if not customer_name:
            return ParseResponse(
                intent="CHECK_BALANCE",
                confidence=0.60,
                spoken_reply="Kis customer ka hisab dekhna hai? Naam boliye.",
                clarification_needed=True,
                raw_transcript=text,
            )
        matched = next((c for c in existing_customers if c["name"].lower() == customer_name.lower()), None)
        if not matched:
            return ParseResponse(
                intent="CHECK_BALANCE",
                customer_name=customer_name,
                confidence=0.80,
                spoken_reply=f"{customer_name} ke naam se koi udhaar darj nahi hai.",
                raw_transcript=text,
            )
        bal = matched["balance_due"]
        reply = (
            f"{matched['name']} ka {bal} rupaye baaki hai."
            if bal > 0
            else f"{matched['name']} ka koi udhaar baaki nahi hai."
        )
        return ParseResponse(
            intent="CHECK_BALANCE",
            customer_name=matched["name"],
            matched_customer_id=matched["id"],
            amount=bal,
            confidence=0.95,
            spoken_reply=reply,
            raw_transcript=text,
        )

    if intent in {"ADD_CREDIT", "ADD_PAYMENT"}:
        if not customer_name and not amount:
            return ParseResponse(
                intent=intent,
                confidence=0.45,
                spoken_reply="Awaz spasht nahi thi. Customer ka naam aur amount phir se boliye.",
                clarification_needed=True,
                raw_transcript=text,
            )
        if not customer_name:
            return ParseResponse(
                intent=intent,
                amount=amount,
                confidence=0.65,
                spoken_reply=f"{amount} rupaye kiske khate mein likhun? Naam boliye.",
                clarification_needed=True,
                raw_transcript=text,
            )
        if not amount:
            return ParseResponse(
                intent=intent,
                customer_name=customer_name,
                matched_customer_id=matched_id,
                confidence=0.65,
                spoken_reply=f"{customer_name} ke liye kitne rupaye likhun?",
                clarification_needed=True,
                raw_transcript=text,
            )

        label = "udhaar" if intent == "ADD_CREDIT" else "jama"
        return ParseResponse(
            intent=intent,
            customer_name=customer_name,
            matched_customer_id=matched_id,
            amount=amount,
            confidence=0.93,
            spoken_reply=f"{customer_name}, {amount} rupaye {label}. Sahi hai?",
            requires_confirmation=True,
            raw_transcript=text,
        )

    return ParseResponse(
        intent="UNKNOWN",
        confidence=0.40,
        spoken_reply="Samajh nahi aaya. Jaise bolein: Ramesh ne do sau pachas ka saman liya.",
        clarification_needed=True,
        raw_transcript=text,
    )