from pydantic import BaseModel

class CityWeather(BaseModel):
    city: str
    temperature_c: float
    windspeed_kmh: float

class MultiCityWeatherResponse(BaseModel):
    count: int
    results: list[CityWeather]

class ErrorResponse(BaseModel):
    error: str
    detail: str