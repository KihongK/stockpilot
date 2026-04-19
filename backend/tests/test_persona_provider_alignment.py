from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.provider_credential import ProviderCredential
from app.schemas.persona import PersonaCreate, PersonaModelUpdate, PersonaUpdate
from app.services.credential_service import CredentialService


def test_persona_schemas_accept_openai_provider() -> None:
    create = PersonaCreate(
        name="openai-agent",
        display_name="OpenAI Agent",
        system_prompt="You are an OpenAI-first persona.",
        llm_provider="openai",
        llm_model="gpt-5",
    )
    update = PersonaUpdate(llm_provider="openai")
    model_update = PersonaModelUpdate(llm_provider="openai", llm_model="gpt-5-mini")

    assert create.llm_provider == "openai"
    assert update.llm_provider == "openai"
    assert model_update.llm_provider == "openai"


def test_persona_schemas_keep_vllm_compatibility() -> None:
    create = PersonaCreate(
        name="local-agent",
        display_name="Local Agent",
        system_prompt="You are a local compatibility persona.",
        llm_provider="vllm",
        llm_model="EXAONE-3.5",
    )

    assert create.llm_provider == "local"


def test_persona_schemas_reject_unknown_provider() -> None:
    with pytest.raises(ValidationError):
        PersonaCreate(
            name="unknown-agent",
            display_name="Unknown Agent",
            system_prompt="prompt",
            llm_provider="gemini",
            llm_model="gemini-2.5-pro",
        )


@pytest.mark.asyncio
async def test_provider_service_uses_codex_token_contract_for_openai(
    db: AsyncSession, test_user
) -> None:
    from app.services.credential_service import CredentialService
    from app.services.provider_service import ProviderService

    await CredentialService(db).store(test_user.id, "openai", "valid-token")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"valid": True}

    with patch("app.services.provider_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        result = await ProviderService(db).test_credential(test_user.id, "openai")

    _, kwargs = mock_client.post.await_args
    assert kwargs["json"] == {"codex_token": "valid-token"}
    assert "Authorization" not in kwargs["headers"]
    assert "X-Sidecar-Token" in kwargs["headers"]
    assert result.valid is True
    assert result.provider == "openai"


@pytest.mark.asyncio
async def test_provider_service_openai_falls_back_to_legacy_codex_credential(
    db: AsyncSession, test_user
) -> None:
    from app.services.provider_service import ProviderService

    encrypted = CredentialService(db).encrypt("legacy-token")
    legacy = ProviderCredential(
        user_id=test_user.id,
        provider="codex",
        encrypted_blob=encrypted,
    )
    db.add(legacy)
    await db.flush()

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"valid": True}

    with patch("app.services.provider_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        result = await ProviderService(db).test_credential(test_user.id, "openai")

    _, kwargs = mock_client.post.await_args
    assert kwargs["json"] == {"codex_token": "legacy-token"}
    assert result.valid is True

    stored = await db.execute(
        select(ProviderCredential).where(
            ProviderCredential.user_id == test_user.id,
            ProviderCredential.provider == "codex",
        )
    )
    assert stored.scalar_one().last_validated_at is not None
