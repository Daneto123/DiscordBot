"""Open-Meteo: free weather API without a key (https://open-meteo.com)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import aiohttp

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

CURRENT_FIELDS = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m"
)
DAILY_FIELDS = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"

# WMO weather codes -> (emoji, description)
WMO_CODES: dict[int, tuple[str, str]] = {
    0: ("☀️", "ясно"),
    1: ("🌤️", "предимно ясно"),
    2: ("⛅", "разкъсана облачност"),
    3: ("☁️", "облачно"),
    45: ("🌫️", "мъгла"),
    48: ("🌫️", "мъгла със скреж"),
    51: ("🌦️", "слаб ръмеж"),
    53: ("🌦️", "ръмеж"),
    55: ("🌧️", "силен ръмеж"),
    56: ("🌧️", "леден ръмеж"),
    57: ("🌧️", "силен леден ръмеж"),
    61: ("🌧️", "слаб дъжд"),
    63: ("🌧️", "дъжд"),
    65: ("🌧️", "силен дъжд"),
    66: ("🌧️", "леден дъжд"),
    67: ("🌧️", "силен леден дъжд"),
    71: ("🌨️", "слаб сняг"),
    73: ("🌨️", "сняг"),
    75: ("❄️", "силен сняг"),
    77: ("🌨️", "снежни зърна"),
    80: ("🌦️", "слаби превалявания"),
    81: ("🌧️", "превалявания"),
    82: ("⛈️", "силни превалявания"),
    85: ("🌨️", "снежни превалявания"),
    86: ("❄️", "силни снежни превалявания"),
    95: ("⛈️", "гръмотевична буря"),
    96: ("⛈️", "буря със слаба градушка"),
    99: ("⛈️", "буря със силна градушка"),
}

WEEKDAYS = ("пон", "вт", "ср", "чет", "пет", "съб", "нед")


class WeatherError(Exception):
    """The weather service could not answer."""


@dataclass(frozen=True)
class Place:
    name: str
    latitude: float
    longitude: float
    region: str = ""
    country: str = ""

    @property
    def label(self) -> str:
        parts = [self.name]
        if self.region and self.region != self.name:
            parts.append(self.region)
        if self.country:
            parts.append(self.country)
        return ", ".join(parts)


@dataclass(frozen=True)
class Current:
    temperature: float
    feels_like: float
    humidity: int
    precipitation: float
    wind_speed: float
    code: int


@dataclass(frozen=True)
class Day:
    day: date
    code: int
    t_max: float
    t_min: float
    rain_chance: int | None


@dataclass(frozen=True)
class Forecast:
    current: Current
    days: list[Day]


def describe(code: int) -> tuple[str, str]:
    return WMO_CODES.get(code, ("🌡️", "неизвестно"))


def geocode_params(city: str) -> dict[str, str]:
    return {"name": city.strip(), "count": "1", "language": "bg", "format": "json"}


def parse_place(data: dict) -> Place | None:
    results = data.get("results") or []
    if not results:
        return None
    r = results[0]
    return Place(
        name=r["name"],
        latitude=float(r["latitude"]),
        longitude=float(r["longitude"]),
        region=r.get("admin1", "") or "",
        country=r.get("country", "") or "",
    )


def forecast_params(place: Place, days: int) -> dict[str, str]:
    return {
        "latitude": f"{place.latitude:.4f}",
        "longitude": f"{place.longitude:.4f}",
        "current": CURRENT_FIELDS,
        "daily": DAILY_FIELDS,
        "timezone": "auto",
        "forecast_days": str(max(1, days)),
    }


def parse_forecast(data: dict) -> Forecast:
    try:
        c = data["current"]
        current = Current(
            temperature=float(c["temperature_2m"]),
            feels_like=float(c["apparent_temperature"]),
            humidity=int(c["relative_humidity_2m"]),
            precipitation=float(c.get("precipitation") or 0),
            wind_speed=float(c["wind_speed_10m"]),
            code=int(c["weather_code"]),
        )
        d = data.get("daily") or {}
        days = []
        for i, day_str in enumerate(d.get("time", [])):
            chance = (d.get("precipitation_probability_max") or [None] * (i + 1))[i]
            days.append(
                Day(
                    day=date.fromisoformat(day_str),
                    code=int(d["weather_code"][i]),
                    t_max=float(d["temperature_2m_max"][i]),
                    t_min=float(d["temperature_2m_min"][i]),
                    rain_chance=None if chance is None else int(chance),
                )
            )
    except (KeyError, TypeError, ValueError, IndexError) as e:
        raise WeatherError(f"неочакван отговор от Open-Meteo: {e}") from None
    return Forecast(current=current, days=days)


def format_current(c: Current) -> str:
    emoji, text = describe(c.code)
    lines = [
        f"{emoji} **{c.temperature:.0f}°C**, {text}",
        f"Усеща се като {c.feels_like:.0f}°C · влажност {c.humidity}% · вятър {c.wind_speed:.0f} км/ч",
    ]
    if c.precipitation > 0:
        lines.append(f"🌧️ валежи {c.precipitation:g} мм за последния час")
    return "\n".join(lines)


def format_day(d: Day, today: date | None = None) -> str:
    emoji, text = describe(d.code)
    is_today = today is not None and d.day == today
    name = "днес" if is_today else f"{WEEKDAYS[d.day.weekday()]} {d.day:%d.%m}"
    rain = f" · 💧{d.rain_chance}%" if d.rain_chance else ""
    return f"`{name:<9}` {emoji} {d.t_min:.0f}…{d.t_max:.0f}°C, {text}{rain}"


async def _get_json(session: aiohttp.ClientSession, url: str, params: dict[str, str]) -> dict:
    try:
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                raise WeatherError(f"Open-Meteo върна грешка {resp.status}")
            return await resp.json()
    except (aiohttp.ClientError, TimeoutError) as e:
        raise WeatherError(f"няма връзка с Open-Meteo ({type(e).__name__})") from None


async def find_place(session: aiohttp.ClientSession, city: str) -> Place | None:
    return parse_place(await _get_json(session, GEOCODING_URL, geocode_params(city)))


async def get_forecast(session: aiohttp.ClientSession, place: Place, days: int) -> Forecast:
    return parse_forecast(await _get_json(session, FORECAST_URL, forecast_params(place, days)))
