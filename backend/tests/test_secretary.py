from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.activity_service import ActivityService


@pytest.mark.asyncio
async def test_query_activities(db: AsyncSession):
    svc = ActivityService(db)
    await svc.log(action_type="chat", summary="First activity")
    await svc.log(action_type="search", summary="Second activity")

    results = await svc.query(limit=100)
    summaries = {r.summary for r in results}

    assert "First activity" in summaries
    assert "Second activity" in summaries


@pytest.mark.asyncio
async def test_query_activities_with_filters(db: AsyncSession):
    svc = ActivityService(db)
    ws_id = uuid4()
    persona_id = uuid4()

    await svc.log(action_type="chat", summary="ws-filtered", workspace_id=ws_id)
    await svc.log(
        action_type="chat",
        summary="persona-filtered",
        persona_id=persona_id,
    )
    await svc.log(action_type="chat", summary="unrelated")

    # Filter by workspace_id
    ws_results = await svc.query(workspace_id=ws_id)
    assert len(ws_results) >= 1
    assert all(r.workspace_id == ws_id for r in ws_results)
    ws_summaries = {r.summary for r in ws_results}
    assert "ws-filtered" in ws_summaries

    # Filter by persona_id
    persona_results = await svc.query(persona_id=persona_id)
    assert len(persona_results) >= 1
    assert all(r.persona_id == persona_id for r in persona_results)
    persona_summaries = {r.summary for r in persona_results}
    assert "persona-filtered" in persona_summaries


@pytest.mark.asyncio
async def test_activity_summary(db: AsyncSession):
    svc = ActivityService(db)
    ws_id = uuid4()

    await svc.log(action_type="chat", summary="chat 1", workspace_id=ws_id)
    await svc.log(action_type="chat", summary="chat 2", workspace_id=ws_id)
    await svc.log(action_type="search", summary="search 1", workspace_id=ws_id)
    await svc.log(action_type="tool_call", summary="tool 1", workspace_id=ws_id)

    # Query all logs for this workspace
    logs = await svc.query(workspace_id=ws_id, limit=100)

    # Compute summary inline (mirrors secretary router logic)
    from collections import Counter

    by_action_type: Counter[str] = Counter()
    for log in logs:
        by_action_type[log.action_type] += 1

    assert by_action_type["chat"] == 2
    assert by_action_type["search"] == 1
    assert by_action_type["tool_call"] == 1
    total = sum(by_action_type.values())
    assert total == 4
