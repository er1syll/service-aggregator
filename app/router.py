import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import StringConstraints, ValidationError

from app.client import ExternalAPIError, GitHubClient
from app.schemes import DeveloperSummary, DevelopersCompareResponse, ErrorResponse

router = APIRouter(prefix="/github", tags=["GitHub"], responses={502: {"model": ErrorResponse}})
Username = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9-]{1,39}$")]


def get_github_client() -> GitHubClient:
    return GitHubClient()


@router.get("/compare")
async def compare_developers(
    client: Annotated[GitHubClient, Depends(get_github_client)],
    users: list[Username] = Query(default=["torvalds", "gvanrossum"], min_length=1, max_length=10),
) -> DevelopersCompareResponse:
    profiles = await asyncio.gather(*(client.get_user(user) for user in users))
    try:
        developers = [
            DeveloperSummary(
                username=p["login"],
                display_name=p.get("name"),
                public_repos=p["public_repos"],
                followers=p["followers"],
                profile_url=p["html_url"],
            )
            for p in profiles
        ]
    except (KeyError, TypeError, ValidationError) as exc:
        raise ExternalAPIError("Invalid GitHub response") from exc
    return DevelopersCompareResponse(count=len(developers), developers=developers)
