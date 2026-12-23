"""Pydantic schemas for inquiries and chat."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class InquiryCreate(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class InquiryRespond(BaseModel):
    status: Literal["responded", "declined"]
    host_response: str | None = Field(default=None, max_length=1000)


class InquiryItem(BaseModel):
    inquiry_id: UUID
    listing_id: UUID
    listing_title: str
    tenant_id: UUID
    tenant_name: str
    host_id: UUID
    host_name: str
    message: str
    status: str
    host_response: str | None = None
    conversation_id: UUID | None = None
    created_at: datetime


class InquiryCreatedResponse(BaseModel):
    inquiry_id: UUID
    conversation_id: UUID


class InquiryRespondResponse(BaseModel):
    inquiry_id: UUID
    status: str


class ConversationItem(BaseModel):
    conversation_id: UUID
    listing_id: UUID | None = None
    listing_title: str | None = None
    counterparty_id: UUID
    counterparty_name: str
    message_count: int
    last_message_at: datetime | None = None
    last_message: str | None = None
    unread_count: int = 0
    inquiry_status: str | None = None


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class MessageItem(BaseModel):
    message_id: int
    conversation_id: UUID
    sender_id: UUID
    body: str
    sent_at: datetime
    read_at: datetime | None = None


class MessagePage(BaseModel):
    items: list[MessageItem]
    has_more: bool = False
    purged_before: datetime | None = None


class ReadResult(BaseModel):
    marked: int


class TicketRequest(BaseModel):
    conversation_id: UUID


class TicketResponse(BaseModel):
    ticket: str
    expires_in: int
