import asyncio

import httpx

from app.config import settings


class ExternalAPIError(Exception):
    def __init__(self, detail: str, status_code: int = 502):
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class GitHubClient:
    def __init__(
        self,
        base_url: str = settings.github_base_url,
        timeout: float = settings.request_timeout,
        max_retries: int = settings.max_retries,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.transport = transport

    async def get_user(self, username: str) -> dict:
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={"Accept": "application/vnd.github+json"},
            transport=self.transport,
        ) as client:
            for attempt in range(1, self.max_retries + 1):
                try:
                    response = await client.get(f"{self.base_url}/users/{username}")
                    response.raise_for_status()
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code < 500:
                        raise ExternalAPIError(
                            f"GitHub rejected user '{username}' (status {exc.response.status_code})"
                        ) from exc
                except httpx.RequestError:
                    pass
                else:
                    try:
                        data = response.json()
                    except ValueError as exc:
                        raise ExternalAPIError("Invalid GitHub JSON") from exc
                    if not isinstance(data, dict):
                        raise ExternalAPIError("Invalid GitHub response")
                    return data

                if attempt < self.max_retries:
                    await asyncio.sleep(0.2 * attempt)
        raise ExternalAPIError(f"GitHub API unavailable after {self.max_retries} attempts")
