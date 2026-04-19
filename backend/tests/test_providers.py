import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_store_and_retrieve_credential(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService

    svc = CredentialService(db)
    cred = await svc.store(test_user.id, "codex", "my-secret-token")

    assert cred.id is not None
    assert cred.provider == "openai"
    assert cred.encrypted_blob != b"my-secret-token"  # must be encrypted

    token = await svc.get_token(test_user.id, "openai")
    assert token == "my-secret-token"


@pytest.mark.asyncio
async def test_store_credential_overwrites(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService

    svc = CredentialService(db)
    await svc.store(test_user.id, "codex", "old-token")
    await svc.store(test_user.id, "openai", "new-token")

    token = await svc.get_token(test_user.id, "codex")
    assert token == "new-token"


@pytest.mark.asyncio
async def test_get_token_missing_returns_none(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService

    svc = CredentialService(db)
    token = await svc.get_token(test_user.id, "nonexistent-provider")
    assert token is None


@pytest.mark.asyncio
async def test_delete_credential(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService

    svc = CredentialService(db)
    await svc.store(test_user.id, "codex", "token-to-delete")
    await svc.delete(test_user.id, "openai")

    token = await svc.get_token(test_user.id, "codex")
    assert token is None


@pytest.mark.asyncio
async def test_list_credentials(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService

    svc = CredentialService(db)
    await svc.store(test_user.id, "codex", "tok1")

    creds = await svc.list_credentials(test_user.id)
    providers = [c.provider for c in creds]
    assert "openai" in providers


@pytest.mark.asyncio
async def test_test_credential_no_stored_token(db: AsyncSession, test_user):
    from app.services.provider_service import ProviderService

    svc = ProviderService(db)
    result = await svc.test_credential(test_user.id, "openai")

    assert result.valid is False
    assert "No credential" in result.detail


@pytest.mark.asyncio
async def test_test_credential_sidecar_ok(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService
    from app.services.provider_service import ProviderService

    # Store a credential first
    await CredentialService(db).store(test_user.id, "codex", "valid-token")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"valid": True}

    with patch("app.services.provider_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        svc = ProviderService(db)
        result = await svc.test_credential(test_user.id, "openai")

    assert result.valid is True
    assert result.provider == "openai"
    mock_client.post.assert_awaited_once_with(
        "http://localhost:4001/v1/auth/test",
        headers={"X-Sidecar-Token": ""},
        json={"codex_token": "valid-token"},
    )


@pytest.mark.asyncio
async def test_test_credential_sidecar_error(db: AsyncSession, test_user):
    from app.services.credential_service import CredentialService
    from app.services.provider_service import ProviderService
    import httpx

    await CredentialService(db).store(test_user.id, "codex", "bad-token")

    with patch("app.services.provider_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(side_effect=httpx.ConnectError("refused"))
        mock_client_cls.return_value = mock_client

        svc = ProviderService(db)
        result = await svc.test_credential(test_user.id, "openai")

    assert result.valid is False
    assert "unreachable" in result.detail


@pytest.mark.asyncio
async def test_test_credential_unsupported_for_claude(db: AsyncSession, test_user):
    from app.services.provider_service import ProviderService

    result = await ProviderService(db).test_credential(test_user.id, "claude")

    assert result.valid is False
    assert "sidecar-tested" in result.detail
