from __future__ import annotations

from collections.abc import Iterable

PRODUCT_PERSONA_PROVIDERS = ("openai", "claude", "local")
LOCAL_PROVIDER_KEYS = ("vllm", "sglang", "rvllm", "ollama", "tgi")

_PERSONA_PROVIDER_ALIASES = {
    "openai": "openai",
    "codex": "openai",
    "claude": "claude",
    "anthropic": "claude",
    "local": "local",
    "vllm": "local",
    "sglang": "local",
    "rvllm": "local",
    "ollama": "local",
    "tgi": "local",
}

_CREDENTIAL_PROVIDER_ALIASES = {
    "openai": "openai",
    "codex": "openai",
    "claude": "claude",
    "anthropic": "claude",
}


def _clean_provider(value: str) -> str:
    provider = value.strip().lower()
    if not provider:
        raise ValueError("Provider cannot be empty")
    return provider


def normalize_persona_provider(value: str) -> str:
    provider = _clean_provider(value)
    normalized = _PERSONA_PROVIDER_ALIASES.get(provider)
    if normalized is None:
        allowed = ", ".join(PRODUCT_PERSONA_PROVIDERS)
        raise ValueError(f"Unsupported persona provider {value!r}. Use one of: {allowed}")
    return normalized


def normalize_credential_provider(value: str) -> str:
    provider = _clean_provider(value)
    normalized = _CREDENTIAL_PROVIDER_ALIASES.get(provider)
    if normalized is None:
        allowed = ", ".join(sorted(_CREDENTIAL_PROVIDER_ALIASES))
        raise ValueError(
            f"Unsupported credential provider {value!r}. Use one of: {allowed}"
        )
    return normalized


def credential_lookup_candidates(value: str) -> tuple[str, ...]:
    normalized = normalize_credential_provider(value)
    if normalized == "openai":
        return ("openai", "codex")
    if normalized == "claude":
        return ("claude", "anthropic")
    return (normalized,)


def normalize_runtime_provider_name(
    value: str, available_provider_names: Iterable[str] | None = None
) -> str:
    provider = _clean_provider(value)

    if provider in LOCAL_PROVIDER_KEYS:
        return provider
    if provider in {"openai", "codex"}:
        return "openai"
    if provider in {"claude", "anthropic"}:
        return "claude"
    if provider != "local":
        raise ValueError(f"Unsupported runtime provider override: {value!r}")

    available = {name.lower() for name in (available_provider_names or ())}
    for candidate in LOCAL_PROVIDER_KEYS:
        if candidate in available:
            return candidate
    return "vllm"
