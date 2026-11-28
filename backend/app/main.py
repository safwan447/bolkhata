import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import (
    commit_transaction,
    fetch_customers_raw,
    get_dashboard_data,
    init_db,
    update_customer_phone,
)
from .parser import parse_utterance
from .schemas import (
    CommitTransactionRequest,
    DashboardResponse,
    ParseRequest,
    ParseResponse,
    UpdatePhoneRequest,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="BolKhata API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "bolkhata-backend"}


@app.get("/api/dashboard", response_model=DashboardResponse)
def read_dashboard():
    return get_dashboard_data()


@app.post("/api/parse", response_model=ParseResponse)
def parse_voice_command(payload: ParseRequest):
    customers = fetch_customers_raw()
    return parse_utterance(payload.transcript, customers)


@app.post("/api/commit")
def commit_ledger_entry(payload: CommitTransactionRequest):
    result = commit_transaction(
        customer_name=payload.customer_name,
        tx_type=payload.tx_type,
        amount=payload.amount,
        note=payload.note,
    )
    return {"status": "saved", "transaction": result}


@app.patch("/api/customers/{customer_id}/phone")
def save_customer_phone(customer_id: int, payload: UpdatePhoneRequest):
    return update_customer_phone(customer_id, payload.phone)


# Serve frontend static files when bundled in a single container (e.g., Render)
STATIC_DIR = os.getenv("STATIC_DIR", "/app/static")
if os.path.isdir(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")