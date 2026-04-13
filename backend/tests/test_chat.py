import pytest
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_get_messages_paginated(db: AsyncSession, test_user):
    from app.models.chat import ChatMessage, ChatSession
    from app.services.chat_service import ChatService

    session = ChatSession(user_id=test_user.id, title="Test Session")
    db.add(session)
    await db.flush()

    for i, role in enumerate(["user", "assistant", "user"]):
        db.add(ChatMessage(session_id=session.id, role=role, content=f"msg {i}"))
    await db.flush()

    messages, total = await ChatService(db).list_messages(session.id, test_user.id, page=1, size=20)

    assert total == 3
    assert len(messages) == 3
    # ASC order: created_at ascending
    contents = [m.content for m in messages]
    assert contents == ["msg 0", "msg 1", "msg 2"]


@pytest.mark.asyncio
async def test_get_messages_forbidden(db: AsyncSession, test_user):
    from uuid import uuid4

    from app.core.exceptions import ForbiddenError
    from app.models.chat import ChatSession
    from app.models.user import User
    from app.services.chat_service import ChatService

    other_user = User(id=uuid4(), email="other@stockpilot.dev", password_hash="x", name="Other")
    db.add(other_user)

    session = ChatSession(user_id=test_user.id, title="Owner Session")
    db.add(session)
    await db.flush()

    with pytest.raises(ForbiddenError):
        await ChatService(db).list_messages(session.id, other_user.id, page=1, size=20)


@pytest.mark.asyncio
async def test_get_messages_empty_session(db: AsyncSession, test_user):
    from app.models.chat import ChatSession
    from app.services.chat_service import ChatService

    session = ChatSession(user_id=test_user.id, title="Empty Session")
    db.add(session)
    await db.flush()

    messages, total = await ChatService(db).list_messages(session.id, test_user.id, page=1, size=20)

    assert total == 0
    assert messages == []


@pytest.mark.asyncio
async def test_get_messages_unauthorized():
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/chat/sessions/00000000-0000-0000-0000-000000000001/messages")

    assert response.status_code == 401
