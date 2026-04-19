from uuid import UUID

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.provider_credential import ProviderCredential
from app.provider_labels import credential_lookup_candidates, normalize_credential_provider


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
        provider_name = normalize_credential_provider(provider)
        lookup_candidates = credential_lookup_candidates(provider_name)
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider.in_(lookup_candidates),
            )
        )
        existing_rows = list(result.scalars().all())
        encrypted = self.encrypt(token)
        existing = next(
            (cred for cred in existing_rows if cred.provider == provider_name),
            existing_rows[0] if existing_rows else None,
        )
        if existing:
            existing.provider = provider_name
            existing.encrypted_blob = encrypted
            existing.last_validated_at = None
            await self.db.flush()
            await self.db.refresh(existing)
            return existing
        cred = ProviderCredential(
            user_id=user_id,
            provider=provider_name,
            encrypted_blob=encrypted,
        )
        self.db.add(cred)
        await self.db.flush()
        await self.db.refresh(cred)
        return cred

    async def get_token(self, user_id: UUID, provider: str) -> str | None:
        """Return decrypted token for a user+provider, or None if not stored."""
        lookup_candidates = credential_lookup_candidates(provider)
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider.in_(lookup_candidates),
            )
        )
        creds = list(result.scalars().all())
        for candidate in lookup_candidates:
            cred = next((row for row in creds if row.provider == candidate), None)
            if cred is not None:
                return self.decrypt(cred.encrypted_blob)
        return None

    async def list_credentials(self, user_id: UUID) -> list[ProviderCredential]:
        result = await self.db.execute(
            select(ProviderCredential)
            .where(ProviderCredential.user_id == user_id)
            .order_by(ProviderCredential.created_at.desc())
        )
        rows = list(result.scalars().all())
        deduped: dict[str, ProviderCredential] = {}
        for row in rows:
            normalized = normalize_credential_provider(row.provider)
            deduped.setdefault(normalized, row)
        return list(deduped.values())

    async def delete(self, user_id: UUID, provider: str) -> None:
        lookup_candidates = credential_lookup_candidates(provider)
        result = await self.db.execute(
            select(ProviderCredential).where(
                ProviderCredential.user_id == user_id,
                ProviderCredential.provider.in_(lookup_candidates),
            )
        )
        creds = list(result.scalars().all())
        for cred in creds:
            await self.db.delete(cred)
