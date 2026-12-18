import asyncio
import httpx
from app.config import settings


class ExternalAPIError(Exception):
    def __init__(self,message:str,status_code:int=502):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class WeatherClient:
    def __init__(self, base_url: str = settings.weather_base_url):
        self.base_url = base_url
        self.timeout = settings.request_timeout
        self.max_retries = settings.max_retries

    async def get_forecast(self, lat: float, lon: float) -> dict:
        url = f"{self.base_url}/forecast"
        params = {"latitude": lat, "longitude": lon, "current_weather": "true"}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for attempt in range(1, self.max_retries + 1):
                try:
                    response = await client.get(url,params=params)
                    if response.status_code >= 500:
                        raise httpx.HTTPStatusError(
                            "Upstream 5xx error", request=response.request, response=response
                        )
                    response.raise_for_status()
                    return response.json()
                except(httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError) as exc:
                    if isinstance(exc,httpx.StatusError) and exc.response.status_code < 500:
                        raise ExternalAPIError(f"Upstream rejected request: {exc.response.status_code}", 502)
                    if attempt == self.max_retries:
                        raise ExternalAPIError("External weather service unavailable after retries", 502)
                    await asyncio.sleep(0.5 * attempt)  # Brief backoff before retry
        raise ExternalAPIError("Unexpected client error", 502)