from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.client import ExternalAPIError
from app.router import router

app = FastAPI(title="GitHub Developer Aggregator")
app.include_router(router)


@app.exception_handler(ExternalAPIError)
async def external_api_exception_handler(request: Request, exc: ExternalAPIError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": "Bad Gateway", "detail": exc.detail},
    )