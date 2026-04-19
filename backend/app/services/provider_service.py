from datetime import datetime, timezone
from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.provider_credential import ProviderCredential
from app.provider_labels import credential_lookup_candidates, normalize_credential_provider
from app.schemas.provider import ProviderCredentialResponse, ProviderTestResponse
from app.services.credential_service import CredentialService


class ProviderService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self._cred_svc = CredentialService(db)

    async def store_credential(
        self, user_id: UUID, provider: str, token: str
    ) -> ProviderCredentialResponse:
        cred = await self._cred_svc.store(user_id, provider, token)
        return ProviderCredentialResponse.model_validate(cred)

    async def list_credentials(self, user_id: UUID) -> list[ProviderCredentialResponse]:
        creds = await self._cred_svc.list_credentials(user_id)
        return [ProviderCredentialResponse.model_validate(c) for c in creds]

    async def delete_credential(self, user_id: UUID, provider: str) -> None:
        await self._cred_svc.delete(user_id, provider)

    async def test_credential(self, user_id: UUID, provider: str) -> ProviderTestResponse:
        """Validate stored credential against the codex-sidecar auth test endpoint."""
        provider_name = normalize_credential_provider(provider)
        if provider_name != "openai":
            return ProviderTestResponse(
                provider=provider_name,
                valid=False,
                detail=(
                    "Only OpenAI / Codex credentials are sidecar-tested in V1; "
                    "Claude credentials are stored but not validated through codex-sidecar."
                ),
            )

        token = await self._cred_svc.get_token(user_id, provider_name)
        if token is None:
            return ProviderTestResponse(
                provider=provider_name, valid=False, detail="No credential stored"
            )

        settings = get_settings()
        sidecar_url = settings.CODEX_SIDECAR_URL
        sidecar_token = settings.SIDECAR_TOKEN

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{sidecar_url}/v1/auth/test",
                    headers={
                        "X-Sidecar-Token": sidecar_token,
                    },
                    json={"codex_token": token},
                )
            if resp.status_code == 200:
                payload = resp.json()
                if payload.get("valid") is True:
                    await self._mark_validated(user_id, provider_name)
                    return ProviderTestResponse(provider=provider_name, valid=True)
                # Mark as validated
                detail = payload.get("error") or "Token validation failed"
                return ProviderTestResponse(provider=provider_name, valid=False, detail=detail)
            return ProviderTestResponse(
                provider=provider_name, valid=False, detail=f"Sidecar returned {resp.status_code}"
            )
        except httpx.RequestError as exc:
            return ProviderTestResponse(
                provider=provider_name, valid=False, detail=f"Sidecar unreachable: {exc}"
            )

    async def _mark_validated(self, user_id: UUID, provider: str) -> None:
        from sqlalchemy import select

        lookup_candidates = credential_lookup_candidates(provider)
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider.in_(lookup_candidates),
            )
        )
        creds = list(result.scalars().all())
        for cred in creds:
            cred.last_validated_at = datetime.now(timezone.utc)
        if creds:
            await self.db.flush()

    async def _get_token_with_alias(self, user_id: UUID, provider: str) -> tuple[str | None, str]:
        for candidate in self._provider_candidates(provider):
            token = await self._cred_svc.get_token(user_id, candidate)
            if token is not None:
                return token, candidate
        return None, provider

    @staticmethod
    def _provider_candidates(provider: str) -> tuple[str, ...]:
        if provider == "openai":
            return ("openai", "codex")
        if provider == "codex":
            return ("codex", "openai")
        return (provider,)
