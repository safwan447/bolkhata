# BolKhata - Voice-First Udhaar Ledger for Indian Merchants

BolKhata is a hands-free, voice-first credit (*udhaar*) and payment (*jama*) ledger built for small Indian retail shops (kirana stores, tea stalls, vegetable carts, pharmacies). Shopkeepers speak naturally in Hinglish or Indian English to log credit sales, record repayments, query balances, and generate localized WhatsApp payment reminders.

## Prerequisites

- **Docker Desktop** (or Docker Engine + Docker Compose) installed and running locally.
- **Zero API Keys Required:** BolKhata boots and operates completely out of the box without any secret keys (`OPENAI_API_KEY` or `GEMINI_API_KEY` are optional).

## Quick Start (One-Command Docker Setup)

```bash
git clone [https://github.com/safwan447/bolkhata.git](https://github.com/safwan447/bolkhata.git)
cd bolkhata
docker compose up --build
```

Open **http://localhost:3000** in Chrome or Edge for live microphone speech recognition and voice playback, or use the built-in command bar and sample utterance chips on any browser.

To stop the containers when done (your SQLite ledger data remains safely saved in the `bolkhata_data` Docker volume):

```bash
docker compose down
```

## Sample Voice Commands

- **Record Credit (*Udhaar*):** `"Ramesh ne do sau pachas ka saman liya, udhaar"`
- **Record Payment (*Jama*):** `"Ramesh ne sau rupaye diye"`
- **Check Balance:** `"Ramesh ka kitna baaki hai?"`
- **Confirm / Cancel:** `"Haan"` / `"Sahi hai"` or `"Nahi"`

## Architecture

- **Frontend (`frontend/`):** Minimalist, data-first HTML/CSS/JS dashboard served via Nginx with browser Web Speech API (`SpeechRecognition` and `speechSynthesis`).
- **Backend (`backend/`):** FastAPI and SQLite with a deterministic Hinglish numeral and intent parser (`backend/app/parser.py`).
- **Database:** Local SQLite persisted in a Docker volume (`bolkhata_data`), pre-seeded with realistic shop customers and transactions.

## Project Structure

```text
bolkhata/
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