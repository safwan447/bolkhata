import difflib
import re
from typing import Optional

from .schemas import IntentType, ParseResponse

# Devanagari -> Latin phonetic mapping so hi-IN speech output parses seamlessly
DEVANAGARI_MAP = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "अं": "an", "ः": "h",
    "ा": "a", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ं": "n", "ँ": "n", "्": "",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "d", "ढ़": "dh", "फ़": "f",
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}

CONSONANTS = set("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहक़ख़ग़ज़ड़ढ़फ़")
MATRAS = set("ािीुूेैोौ्")


def normalize_indic_to_latin(text: str) -> str:
    """Transliterate Devanagari script into readable Hinglish tokens while preserving ASCII."""
    out = []
    chars = list(text)
    for i, ch in enumerate(chars):
        if ch in DEVANAGARI_MAP:
            out.append(DEVANAGARI_MAP[ch])
            # Add implicit schwa 'a' after bare consonant if followed by another consonant
            if ch in CONSONANTS and i + 1 < len(chars):
                nxt = chars[i + 1]
                if nxt in CONSONANTS:
                    out.append("a")
        else:
            out.append(ch)
    return "".join(out)


ONES = {
    "ek": 1, "one": 1,
    "do": 2, "two": 2,
    "teen": 3, "tin": 3, "three": 3,
    "char": 4, "chaar": 4, "four": 4,
    "paanch": 5, "panch": 5, "five": 5,
    "chhe": 6, "che": 6, "chhah": 6, "six": 6,
    "saat": 7, "sat": 7, "seven": 7,
    "aath": 8, "ath": 8, "eight": 8,
    "nau": 9, "nine": 9,
}

TEENS_AND_TENS = {
    "das": 10, "ten": 10,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19,
    "bees": 20, "bis": 20, "twenty": 20,
    "pachees": 25, "pachis": 25,
    "tees": 30, "tis": 30, "thirty": 30,
    "paintees": 35,
    "chalis": 40, "chaalis": 40, "forty": 40,
    "pachas": 50, "pachaas": 50, "fifty": 50,
    "saath": 60, "sath": 60, "sixty": 60,
    "sattar": 70, "seventy": 70,
    "pachattar": 75,
    "assi": 80, "eighty": 80,
    "nabbe": 90, "ninety": 90,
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
    "udhaar", "udhar", "jama", "rupaye", "rupay", "rupaiye", "rupees", "rs", "inr",
    "saman", "saaman", "liya", "liye", "diya", "diye", "de", "kar", "kiya",
    "kitna", "kitne", "baaki", "baki", "hisab", "hisaab", "hai", "hain", "he",
    "batao", "bata", "likho", "likh", "do", "add", "credit", "payment",
    "paid", "took", "balance", "for", "from", "to", "aaj", "abhi",
}

CONFIRM_WORDS = {"haan", "han", "ha", "yes", "sahi", "sahi hai", "theek hai", "thik hai", "ok", "okay", "confirm"}
CANCEL_WORDS = {"nahi", "nahin", "no", "cancel", "galat", "mat", "ruko", "hatao"}

PAYMENT_MARKERS = {"diye", "diya", "jama", "paid", "returned", "wapas", "vaapas", "vasool"}
BALANCE_MARKERS = {"kitna", "kitne", "baaki", "baki", "hisab", "hisaab", "balance", "total", "batao"}
CREDIT_MARKERS = {"udhaar", "udhar", "liya", "liye", "saman", "saaman", "credit", "took", "khata", "likho"}


def extract_amount(text: str) -> Optional[int]:
    cleaned = re.sub(r"[₹,]", " ", text.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    digit_match = re.search(r"\b(\d{1,6})\b", cleaned)
    if digit_match:
        return int(digit_match.group(1))

    for phrase, val in SPECIAL_FRACTIONS.items():
        if phrase in cleaned:
            return val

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
        elif tok in {"sau", "so", "hundred"}:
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

    number_vocab = set(ONES) | set(TEENS_AND_TENS) | {"sau", "so", "hundred", "hazaar", "hazar", "thousand", "dedh", "dhai", "sadhe"}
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
    original_text = transcript.strip()
    latin_text = normalize_indic_to_latin(original_text)
    lower = re.sub(r"[?.!,।]", "", latin_text.lower()).strip()

    if lower in CONFIRM_WORDS:
        return ParseResponse(
            intent="CONFIRM",
            confidence=0.98,
            spoken_reply="Entry confirm kar di gayi hai.",
            raw_transcript=original_text,
        )

    if lower in CANCEL_WORDS:
        return ParseResponse(
            intent="CANCEL",
            confidence=0.98,
            spoken_reply="Theek hai, entry cancel kar di.",
            raw_transcript=original_text,
        )

    words = set(re.findall(r"[a-z]+", lower))
    amount = extract_amount(lower)
    customer_name, matched_id, ambiguous_names = extract_customer_name(latin_text, existing_customers)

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
            raw_transcript=original_text,
        )

    if intent == "CHECK_BALANCE":
        if not customer_name:
            return ParseResponse(
                intent="CHECK_BALANCE",
                confidence=0.60,
                spoken_reply="Kis customer ka hisab dekhna hai? Naam boliye.",
                clarification_needed=True,
                raw_transcript=original_text,
            )
        matched = next((c for c in existing_customers if c["name"].lower() == customer_name.lower()), None)
        if not matched:
            return ParseResponse(
                intent="CHECK_BALANCE",
                customer_name=customer_name,
                confidence=0.80,
                spoken_reply=f"{customer_name} ke naam se koi udhaar darj nahi hai.",
                raw_transcript=original_text,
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
            raw_transcript=original_text,
        )

    if intent in {"ADD_CREDIT", "ADD_PAYMENT"}:
        if not customer_name and not amount:
            return ParseResponse(
                intent=intent,
                confidence=0.45,
                spoken_reply="Awaz spasht nahi thi. Naam aur amount phir se boliye.",
                clarification_needed=True,
                raw_transcript=original_text,
            )
        if not customer_name:
            return ParseResponse(
                intent=intent,
                amount=amount,
                confidence=0.65,
                spoken_reply=f"{amount} rupaye kiske khate mein likhun? Naam boliye.",
                clarification_needed=True,
                raw_transcript=original_text,
            )
        if not amount:
            return ParseResponse(
                intent=intent,
                customer_name=customer_name,
                matched_customer_id=matched_id,
                confidence=0.65,
                spoken_reply=f"{customer_name} ke liye kitne rupaye likhun?",
                clarification_needed=True,
                raw_transcript=original_text,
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
            raw_transcript=original_text,
        )

    return ParseResponse(
        intent="UNKNOWN",
        confidence=0.40,
        spoken_reply="Samajh nahi aaya. Jaise bolein: Ramesh ne 250 ka saman liya.",
        clarification_needed=True,
        raw_transcript=original_text,
    )