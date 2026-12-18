from pydantic import BaseModel


class DeveloperSummary(BaseModel):
    username: str
    display_name: str | None
    public_repos: int
    followers: int
    profile_url: str


class DevelopersCompareResponse(BaseModel):
    count: int
    developers: list[DeveloperSummary]


class ErrorResponse(BaseModel):
    error: str
    detail: str