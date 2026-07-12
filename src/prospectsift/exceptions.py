class ProspectSiftError(Exception):
    """Base exception for ProspectSift."""


class ExtractionError(ProspectSiftError):
    """Raised when a provider cannot extract content."""


class ProviderConfigurationError(ProspectSiftError):
    """Raised when a requested provider is unknown or misconfigured."""


class DiscoveryError(ProspectSiftError):
    """Raised when company discovery cannot return a usable response."""
