import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.schemas.cron_job import CronJobCreate, CronJobUpdate
from app.schemas.persona import PersonaCreate
from app.services.cron_service import CronService
from app.services.persona_service import PersonaService


async def _make_persona(db: AsyncSession, name: str) -> object:
    return await PersonaService(db).create(
        PersonaCreate(
            name=name,
            display_name=name,
            system_prompt="test prompt",
            llm_provider="vllm",
            llm_model="EXAONE-3.5",
        )
    )


async def _make_cron_job(db: AsyncSession, name: str, persona_id, **kwargs) -> object:
    body = CronJobCreate(
        name=name,
        target_persona_id=persona_id,
        cron_expression="0 * * * *",
        task_template={"task": "test"},
        **kwargs,
    )
    return await CronService(db).create(body)


@pytest.mark.asyncio
async def test_create_cron_job(db: AsyncSession):
    persona = await _make_persona(db, "cron-create-persona")
    job = await _make_cron_job(db, "cron-create-job", persona.id)

    assert job.name == "cron-create-job"
    assert job.target_persona_id == persona.id
    assert job.cron_expression == "0 * * * *"
    assert job.task_template == {"task": "test"}
    assert job.is_active is True
    assert job.creator_type == "user"
    assert job.id is not None
    assert job.created_at is not None


@pytest.mark.asyncio
async def test_get_cron_job(db: AsyncSession):
    persona = await _make_persona(db, "cron-get-persona")
    created = await _make_cron_job(db, "cron-get-job", persona.id)

    fetched = await CronService(db).get(created.id)

    assert fetched.id == created.id
    assert fetched.name == created.name
    assert fetched.target_persona_id == persona.id


@pytest.mark.asyncio
async def test_list_cron_jobs(db: AsyncSession):
    from app.schemas.workspace import WorkspaceCreate
    from app.services.workspace_service import WorkspaceService

    persona_svc = PersonaService(db)
    manager = await persona_svc.create(
        PersonaCreate(
            name="cron-list-manager",
            display_name="Manager",
            system_prompt="manage",
            llm_provider="claude",
            llm_model="claude-sonnet-4-20250514",
            role="manager",
        )
    )
    ws = await WorkspaceService(db).create(
        WorkspaceCreate(name="cron-list-ws"), manager_persona_id=manager.id
    )

    agent = await _make_persona(db, "cron-list-agent")

    svc = CronService(db)
    job1 = await svc.create(
        CronJobCreate(
            name="cron-list-job1",
            target_persona_id=agent.id,
            workspace_id=ws.id,
            cron_expression="0 * * * *",
            task_template={"task": "1"},
        )
    )
    job2 = await svc.create(
        CronJobCreate(
            name="cron-list-job2",
            target_persona_id=agent.id,
            workspace_id=ws.id,
            cron_expression="0 * * * *",
            task_template={"task": "2"},
        )
    )

    # Deactivate job2
    await svc.update(job2.id, CronJobUpdate(is_active=False))

    # Filter by workspace_id
    ws_results = await svc.list_all(workspace_id=ws.id)
    ws_ids = {j.id for j in ws_results}
    assert job1.id in ws_ids
    assert job2.id in ws_ids

    # Filter by is_active=True
    active_results = await svc.list_all(workspace_id=ws.id, is_active=True)
    active_ids = {j.id for j in active_results}
    assert job1.id in active_ids
    assert job2.id not in active_ids

    # Filter by is_active=False
    inactive_results = await svc.list_all(workspace_id=ws.id, is_active=False)
    inactive_ids = {j.id for j in inactive_results}
    assert job2.id in inactive_ids
    assert job1.id not in inactive_ids


@pytest.mark.asyncio
async def test_update_cron_job(db: AsyncSession):
    persona = await _make_persona(db, "cron-update-persona")
    job = await _make_cron_job(db, "cron-update-job", persona.id)

    updated = await CronService(db).update(
        job.id,
        CronJobUpdate(name="cron-updated-name", cron_expression="30 6 * * *"),
    )

    assert updated.name == "cron-updated-name"
    assert updated.cron_expression == "30 6 * * *"
    assert updated.target_persona_id == persona.id


@pytest.mark.asyncio
async def test_delete_cron_job(db: AsyncSession):
    persona = await _make_persona(db, "cron-delete-persona")
    job = await _make_cron_job(db, "cron-delete-job", persona.id)

    await CronService(db).delete(job.id)

    with pytest.raises(NotFoundError):
        await CronService(db).get(job.id)


@pytest.mark.asyncio
async def test_trigger_now(db: AsyncSession):
    persona = await _make_persona(db, "cron-trigger-persona")
    job = await _make_cron_job(db, "cron-trigger-job", persona.id)

    svc = CronService(db)
    run = await svc.trigger_now(job.id)

    assert run.cron_job_id == job.id
    assert run.status == "queued"
    assert run.id is not None


@pytest.mark.asyncio
async def test_get_runs(db: AsyncSession):
    persona = await _make_persona(db, "cron-runs-persona")
    job = await _make_cron_job(db, "cron-runs-job", persona.id)

    svc = CronService(db)
    await svc.trigger_now(job.id)
    await svc.trigger_now(job.id)
    await svc.trigger_now(job.id)

    runs = await svc.get_runs(job.id, limit=10)
    assert len(runs) == 3
    assert all(r.cron_job_id == job.id for r in runs)
    assert all(r.status == "queued" for r in runs)

    # Verify limit is respected
    limited = await svc.get_runs(job.id, limit=2)
    assert len(limited) == 2
