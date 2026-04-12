from datetime import datetime, timezone
from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.provider_credential import ProviderCredential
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
        """Validate stored credential by pinging the codex sidecar auth test endpoint."""
        token = await self._cred_svc.get_token(user_id, provider)
        if token is None:
            return ProviderTestResponse(provider=provider, valid=False, detail="No credential stored")

        settings = get_settings()
        sidecar_url = settings.CODEX_SIDECAR_URL
        sidecar_token = settings.SIDECAR_TOKEN

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{sidecar_url}/v1/auth/test",
                    headers={
                        "X-Sidecar-Token": sidecar_token,
                        "Authorization": f"Bearer {token}",
                    },
                    json={"provider": provider},
                )
            if resp.status_code == 200:
                # Mark as validated
                await self._mark_validated(user_id, provider)
                return ProviderTestResponse(provider=provider, valid=True)
            return ProviderTestResponse(
                provider=provider, valid=False, detail=f"Sidecar returned {resp.status_code}"
            )
        except httpx.RequestError as exc:
            return ProviderTestResponse(
                provider=provider, valid=False, detail=f"Sidecar unreachable: {exc}"
            )

    async def _mark_validated(self, user_id: UUID, provider: str) -> None:
        from sqlalchemy import select

        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider == provider,
            )
        )
        cred = result.scalar_one_or_none()
        if cred:
            cred.last_validated_at = datetime.now(timezone.utc)
            await self.db.flush()
