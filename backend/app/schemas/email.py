from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

from app.models.email import EmailCategory, EmailStatus, SentimentType, UrgencyLevel


class EmailCreate(BaseModel):
    subject: str = Field(..., min_length=2, max_length=250)
    sender: EmailStr
    body: str = Field(..., min_length=5, max_length=20000)
    assigned_department: Optional[str] = Field(default=None, max_length=80)


class EmailAssignRequest(BaseModel):
    assigned_department: Optional[str] = Field(default=None, min_length=2, max_length=80)
    assigned_to: Optional[str] = Field(default=None, max_length=100)
    urgency: Optional[UrgencyLevel] = None
    status: Optional[EmailStatus] = None


class EmailReplyDraftUpdate(BaseModel):
    reply_draft: str = Field(..., min_length=5, max_length=10000)
    reply_approved: bool = False


class EmailResponse(BaseModel):
    id: str
    subject: str
    sender: str
    body: str
    category: Optional[EmailCategory] = None
    urgency: UrgencyLevel
    sentiment: Optional[SentimentType] = None
    summary: Optional[str] = None
    reply_draft: Optional[str] = None
    reply_approved: bool = False
    assigned_department: str
    assigned_to: Optional[str] = None
    status: EmailStatus
    ai_provider: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
