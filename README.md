# BolKhata - Voice-First Udhaar Ledger for Indian Merchants

BolKhata is a hands-free, voice-first credit (*udhaar*) and payment (*jama*) ledger built for small Indian retail shops (kirana stores, tea stalls, vegetable carts, pharmacies). Shopkeepers speak naturally in Hinglish, Hindi, Kannada, Tamil, or Indian English to log credit sales, record repayments, query balances, and send localized WhatsApp payment reminders.

## Live Demo

- **Live URL:** [https://bolkhata-s4cx.onrender.com](https://bolkhata-s4cx.onrender.com)
- **Note on Cold Starts:** This prototype is hosted on Render's free tier, which automatically spins down after 15 minutes of inactivity. If the server has been idle, the initial page load may take **about 50 seconds** to wake up. Kindly wait for the initial response to complete; once active, all voice and ledger interactions run instantaneously.
- **Browser Tip:** Open the link in **Google Chrome** or **Microsoft Edge** and allow microphone permissions for live voice recognition and speech playback.

## Core Features

- **Hands-Free Voice Entry:** Press `Space` or click **Speak** to log *udhaar* (credit), *jama* (payments), or balance inquiries in `en-IN` (Hinglish), `hi-IN` (Hindi, including Devanagari script transliteration), `kn-IN` (Kannada), or `ta-IN` (Tamil).
- **Two-Step Confirmation Guard:** Every parsed transaction is read back aloud and requires explicit confirmation (`"Haan"` or clicking **Confirm**) before committing to the ledger.
- **WhatsApp Payment Reminders:** Clicking **Remind** next to any customer with a pending balance opens a modal to save their mandatory 10-digit Indian mobile number (auto-prefixed with `+91`) and launch a pre-filled `wa.me` WhatsApp reminder in Hindi/Hinglish.
- **Fallback Command Bar & Sample Chips:** Supports typed commands and one-click sample utterances when testing without a microphone.

## Prerequisites (Local Setup)

- **Docker Desktop** (or Docker Engine + Docker Compose) installed on your machine.
- **Keep Docker Running:** When running the project locally, **Docker Desktop must remain open and running in the background** for the entire duration you use the app. Closing Docker Desktop stops the containers and makes `http://localhost:3000` unreachable.
- **Free Local Ports:** Ensure ports `3000` (frontend) and `8000` (backend API) are not occupied by other local services.
- **Zero API Keys Required:** BolKhata boots and operates completely out of the box without any secret keys (`OPENAI_API_KEY` or `GEMINI_API_KEY` are optional).

## Quick Start (One-Command Docker Setup)

1. Open **Docker Desktop** and wait until the engine status shows **Engine running**.
2. Clone the repository and start the containers:

```bash
git clone [https://github.com/safwan447/bolkhata.git](https://github.com/safwan447/bolkhata.git)
cd bolkhata
docker compose up --build
```

3. Keep Docker Desktop open in the background and open **http://localhost:3000** in Chrome or Edge for live microphone speech recognition and voice playback (backend health check is available at `http://localhost:8000/api/health`).

4. When you are finished using the app, stop the containers cleanly before closing Docker Desktop (your SQLite ledger data remains safely saved in the `bolkhata_data` Docker volume):

```bash
docker compose down
```

## Sample Voice Commands

- **Record Credit (*Udhaar*):** `"Ramesh ne do sau pachas ka saman liya, udhaar"`
- **Record Payment (*Jama*):** `"Ramesh ne sau rupaye diye"`
- **Check Balance:** `"Ramesh ka kitna baaki hai?"`
- **Confirm / Cancel:** `"Haan"` / `"Sahi hai"` or `"Nahi"`

## Architecture

- **Frontend (`frontend/`):** Minimalist, data-first HTML/CSS/JS dashboard with browser Web Speech API (`SpeechRecognition` and `speechSynthesis`) and one-click `wa.me` WhatsApp reminder links.
- **Backend (`backend/`):** FastAPI and SQLite with a deterministic Devanagari/Hinglish numeral and intent parser (`backend/app/parser.py`).
- **Database:** Local SQLite persisted in a Docker volume (`bolkhata_data`), pre-seeded with realistic shop customers and transactions.

## Project Structure

```text
bolkhata/
├── Dockerfile
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── schemas.py
│       ├── parser.py
│       ├── database.py
│       └── main.py
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    └── public/
        ├── index.html
        ├── styles.css
        └── app.js
```