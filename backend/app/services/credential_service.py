from uuid import UUID

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.provider_credential import ProviderCredential


class CredentialService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self._fernet = Fernet(get_settings().ENCRYPTION_KEY.encode())

    def encrypt(self, plaintext: str) -> bytes:
        return self._fernet.encrypt(plaintext.encode())

    def decrypt(self, ciphertext: bytes) -> str:
        return self._fernet.decrypt(ciphertext).decode()

    async def store(self, user_id: UUID, provider: str, token: str) -> ProviderCredential:
        """Encrypt and store (or replace) a provider token."""
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider == provider,
            )
        )
        existing = result.scalar_one_or_none()
        encrypted = self.encrypt(token)
        if existing:
            existing.encrypted_blob = encrypted
            existing.last_validated_at = None
            await self.db.flush()
            await self.db.refresh(existing)
            return existing
        cred = ProviderCredential(
            user_id=user_id,
            provider=provider,
            encrypted_blob=encrypted,
        )
        self.db.add(cred)
        await self.db.flush()
        await self.db.refresh(cred)
        return cred

    async def get_token(self, user_id: UUID, provider: str) -> str | None:
        """Return decrypted token for a user+provider, or None if not stored."""
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider == provider,
            )
        )
        cred = result.scalar_one_or_none()
        if cred is None:
            return None
        return self.decrypt(cred.encrypted_blob)

    async def list_credentials(self, user_id: UUID) -> list[ProviderCredential]:
        result = await self.db.execute(
            select(ProviderCredential).where(ProviderCredential.user_id == user_id)
        )
        return list(result.scalars().all())

    async def delete(self, user_id: UUID, provider: str) -> None:
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider == provider,
            )
        )
        cred = result.scalar_one_or_none()
        if cred:
            await self.db.delete(cred)
