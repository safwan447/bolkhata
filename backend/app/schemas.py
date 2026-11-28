from typing import Literal, Optional
from pydantic import BaseModel, Field


IntentType = Literal[
    "ADD_CREDIT",
    "ADD_PAYMENT",
    "CHECK_BALANCE",
    "CONFIRM",
    "CANCEL",
    "UNKNOWN",
]


class ParseRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=500)
    language: str = Field(default="en-IN")


class ParseResponse(BaseModel):
    intent: IntentType
    customer_name: Optional[str] = None
    matched_customer_id: Optional[int] = None
    amount: Optional[int] = None
    confidence: float
    spoken_reply: str
    requires_confirmation: bool = False
    clarification_needed: bool = False
    raw_transcript: str


class CommitTransactionRequest(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    tx_type: Literal["CREDIT", "PAYMENT"]
    amount: int = Field(..., gt=0, le=1000000)
    note: str = Field(default="Voice entry")


class UpdatePhoneRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)


class TransactionRecord(BaseModel):
    id: int
    customer_id: int
    customer_name: str
    tx_type: Literal["CREDIT", "PAYMENT"]
    amount: int
    note: str
    created_at: str


class CustomerSummary(BaseModel):
    id: int
    name: str
    phone: str
    balance_due: int
    last_activity: str
    reminder_message: str
    whatsapp_url: str


class DashboardResponse(BaseModel):
    engine_mode: str
    total_pending_udhaar: int
    collected_today: int
    collected_yesterday: int
    credit_issued_today: int
    active_credit_customers: int
    customers: list[CustomerSummary]
    recent_transactions: list[TransactionRecord]