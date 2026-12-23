"""HTTP and WebSocket routes for inquiries and chat."""

import asyncio
import contextlib
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect

from app.core.deps import current_user, get_db
from app.core.events import bus, chat_topic
from app.modules.chat import realtime, service
from app.modules.chat.schemas import (
    ConversationItem,
    InquiryCreate,
    InquiryCreatedResponse,
    InquiryItem,
    InquiryRespond,
    InquiryRespondResponse,
    MessageCreate,
    MessageItem,
    MessagePage,
    ReadResult,
    TicketRequest,
    TicketResponse,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler, get_db_handler

router = APIRouter(tags=["chat"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
User = Annotated[dict[str, Any], Depends(current_user)]
Tenant = Annotated[dict[str, Any], Depends(require(Cap.INQUIRY_SEND))]


@router.post(
    "/listings/{listing_id}/inquiries",
    response_model=InquiryCreatedResponse,
    operation_id="chat_create_inquiry",
)
async def post_inquiry(
    listing_id: UUID, body: InquiryCreate, user: Tenant, db: Db
) -> InquiryCreatedResponse:
    return await service.create_inquiry(db, user["id"], listing_id, body)


@router.get("/me/inquiries", response_model=list[InquiryItem], operation_id="chat_my_inquiries")
async def my_inquiries(user: User, db: Db) -> list[InquiryItem]:
    return await service.list_inquiries(db, user["id"])


@router.post(
    "/inquiries/{inquiry_id}/respond",
    response_model=InquiryRespondResponse,
    operation_id="chat_respond_inquiry",
)
async def post_respond_inquiry(
    inquiry_id: UUID, body: InquiryRespond, user: User, db: Db
) -> InquiryRespondResponse:
    return await service.respond_inquiry(db, user["id"], inquiry_id, body)


@router.get(
    "/me/conversations", response_model=list[ConversationItem], operation_id="chat_my_conversations"
)
async def my_conversations(user: User, db: Db) -> list[ConversationItem]:
    return await service.list_conversations(db, user["id"])


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessagePage,
    operation_id="chat_list_messages",
)
async def get_messages(
    conversation_id: UUID,
    user: User,
    db: Db,
    before: int | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> MessagePage:
    return await service.list_messages(db, user["id"], conversation_id, before, limit)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageItem,
    operation_id="chat_send_message",
)
async def post_message(
    conversation_id: UUID, body: MessageCreate, user: User, db: Db
) -> MessageItem:
    return await service.send_message(db, user["id"], conversation_id, body)


@router.post(
    "/conversations/{conversation_id}/read",
    response_model=ReadResult,
    operation_id="chat_mark_read",
)
async def post_read(conversation_id: UUID, user: User, db: Db) -> ReadResult:
    return await service.mark_read(db, user["id"], conversation_id)


@router.post("/ws/ticket", response_model=TicketResponse, operation_id="chat_ws_ticket")
async def post_ticket(body: TicketRequest, user: User, db: Db) -> TicketResponse:
    return await service.issue_ws_ticket(db, user["id"], body.conversation_id)


@router.websocket("/ws/chat")
async def ws_chat(ws: WebSocket, ticket: str) -> None:
    """Server push only: messages are sent over REST, the socket delivers them live."""
    redeemed = realtime.redeem_ticket(ticket)
    if redeemed is None:
        await ws.close(code=4401)
        return
    user_id, conversation_id = redeemed
    await service.assert_participant(get_db_handler(), user_id, conversation_id)
    await ws.accept()

    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def forward(payload: dict[str, Any]) -> None:
        await queue.put(payload)

    unsubscribe = bus.subscribe(chat_topic(conversation_id), forward)
    realtime.connected(conversation_id, user_id)

    async def pump() -> None:
        while True:
            payload = await queue.get()
            if payload.get("type") == "message":
                await ws.send_json({"type": "message", "message": payload["message"]})
            else:
                await ws.send_json({"type": payload["type"]})

    pump_task = asyncio.create_task(pump())
    try:
        while True:
            await ws.receive_text()  # ignore content; raises when the client goes away
    except WebSocketDisconnect:
        pass
    finally:
        pump_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await pump_task
        unsubscribe()
        realtime.disconnected(conversation_id, user_id)
