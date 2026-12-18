import httpx
import pytest
from fastapi.testclient import TestClient
from app.client import ExternalAPIError, GitHubClient
from app.main import app
from app.router import get_github_client

client = TestClient(app)


# Test 1: Happy path + parallel fetch + schema mapping (no raw GitHub fields leaked)
def test_compare_developers_success():
    class FakeGitHubClient:
        async def get_user(self, username: str) -> dict:
            return {
                "login": username,
                "id": 999999,  # Raw field that must NOT leak into response
                "name": f"{username.capitalize()} Dev",
                "public_repos": 42,
                "followers": 1000,
                "html_url": f"https://github.com/{username}",
            }

    app.dependency_overrides[get_github_client] = lambda: FakeGitHubClient()
    response = client.get("/github/compare?users=alice&users=bob")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["developers"]) == 2
    assert body["developers"][0] == {
        "username": "alice",
        "display_name": "Alice Dev",
        "public_repos": 42,
        "followers": 1000,
        "profile_url": "https://github.com/alice",
    }
    assert "id" not in body["developers"][0]


# Test 2: External API error converts cleanly into 502 instead of 500
def test_compare_developers_upstream_error_returns_502():
    class FailingGitHubClient:
        async def get_user(self, username: str) -> dict:
            raise ExternalAPIError(detail="GitHub API unavailable after 3 attempts", status_code=502)

    app.dependency_overrides[get_github_client] = lambda: FailingGitHubClient()
    response = client.get("/github/compare?users=alice")
    app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "error": "Bad Gateway",
        "detail": "GitHub API unavailable after 3 attempts",
    }


# Test 3: Client retries on 5xx and succeeds on the 3rd attempt
@pytest.mark.asyncio
async def test_client_retries_on_503_and_recovers():
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            return httpx.Response(503, json={"message": "Service Unavailable"})
        return httpx.Response(
            200,
            json={
                "login": "torvalds",
                "name": "Linus Torvalds",
                "public_repos": 8,
                "followers": 200000,
                "html_url": "https://github.com/torvalds",
            },
        )

    transport = httpx.MockTransport(handler)
    gh_client = GitHubClient(max_retries=3, transport=transport)

    result = await gh_client.get_user("torvalds")
    assert call_count == 3
    assert result["login"] == "torvalds"


# Test 4: Client retries on TimeoutException and raises ExternalAPIError after max_retries
@pytest.mark.asyncio
async def test_client_raises_after_timeout_retries():
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        raise httpx.ReadTimeout("Connection timed out", request=request)

    transport = httpx.MockTransport(handler)
    gh_client = GitHubClient(max_retries=2, transport=transport)

    with pytest.raises(ExternalAPIError) as exc_info:
        await gh_client.get_user("torvalds")

    assert call_count == 2
    assert exc_info.value.status_code == 502