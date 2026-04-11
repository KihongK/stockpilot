from .base import BaseLLMProvider, ProviderCapability, ProviderConfig


class ProviderRegistry:
    """Singleton registry — registers provider factories and caches instances."""

    def __init__(self):
        self._factories: dict[str, type[BaseLLMProvider]] = {}
        self._instances: dict[str, BaseLLMProvider] = {}

    def register(self, provider_type: str, factory: type[BaseLLMProvider]) -> None:
        self._factories[provider_type] = factory

    def get(self, config: ProviderConfig) -> BaseLLMProvider:
        key = f"{config.provider_type}:{config.model}"
        if key not in self._instances:
            factory = self._factories.get(config.provider_type)
            if factory is None:
                raise KeyError(f"No provider registered for type: {config.provider_type!r}")
            self._instances[key] = factory(config)
        return self._instances[key]

    def get_by_name(self, name: str) -> BaseLLMProvider | None:
        return self._instances.get(name)

    def list_providers(self) -> list[str]:
        return list(self._factories.keys())

    def list_capabilities(self, provider_type: str) -> set[ProviderCapability]:
        factory = self._factories.get(provider_type)
        if factory is None:
            return set()
        # Instantiate a dummy to call get_capabilities — factories must support this
        # Instead, check if the class has a class-level capabilities attribute
        caps = getattr(factory, "_capabilities", None)
        if caps is not None:
            return caps
        return set()


provider_registry = ProviderRegistry()
