from dataclasses import dataclass, field
from httpx import AsyncClient


@dataclass
class Dependencies:
    """Injected dependencies available to all tools via RunContext."""

    http_client: AsyncClient = field(default_factory=AsyncClient)
    user_timezone: str = "UTC"
    max_search_results: int = 5
