"""HTTP routes for inquiries and chat."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import current_user, get_db
from app.modules.chat.schemas import (
    ConversationItem,
    InquiryCreate,
    InquiryCreatedResponse,
    InquiryItem,
    InquiryRespond,
    MessageCreate,
    MessageItem,
)
from app.modules.chat.service import (
    create_inquiry,
    list_conversations,
    list_inquiries,
    list_messages,
    respond_inquiry,
    send_message,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["chat"])


@router.post(
    "/listings/{listing_id}/inquiries",
    response_model=InquiryCreatedResponse,
    operation_id="chat_create_inquiry",
)
async def post_inquiry(
    listing_id: UUID,
    body: InquiryCreate,
    user: Annotated[dict[str, Any], Depends(require(Cap.INQUIRY_SEND))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> InquiryCreatedResponse:
    return await create_inquiry(db, user["id"], listing_id, body)


@router.get("/me/inquiries", response_model=list[InquiryItem], operation_id="chat_my_inquiries")
async def my_inquiries(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> list[InquiryItem]:
    return await list_inquiries(db, user["id"])


@router.post(
    "/inquiries/{inquiry_id}/respond",
    response_model=dict[str, str],
    operation_id="chat_respond_inquiry",
)
async def post_respond_inquiry(
    inquiry_id: UUID,
    body: InquiryRespond,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> dict[str, str]:
    return await respond_inquiry(db, user["id"], inquiry_id, body)


@router.get(
    "/me/conversations",
    response_model=list[ConversationItem],
    operation_id="chat_my_conversations",
)
async def my_conversations(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> list[ConversationItem]:
    return await list_conversations(db, user["id"])


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageItem],
    operation_id="chat_list_messages",
)
async def get_messages(
    conversation_id: UUID,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> list[MessageItem]:
    return await list_messages(db, user["id"], conversation_id)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageItem,
    operation_id="chat_send_message",
)
async def post_message(
    conversation_id: UUID,
    body: MessageCreate,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> MessageItem:
    return await send_message(db, user["id"], conversation_id, body)
