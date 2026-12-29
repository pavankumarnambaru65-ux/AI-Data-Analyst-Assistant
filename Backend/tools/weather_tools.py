
import math

from tools.api_error_tools import (
    execute_request_with_retry
)


GEOCODING_API_URL = (
    "https://geocoding-api.open-meteo.com/v1/search"
)

WEATHER_API_URL = (
    "https://api.open-meteo.com/v1/forecast"
)


WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail"
}


def validate_city_name(city):

    if not isinstance(city, str):

        raise ValueError(
            "City name must be a string."
        )

    city = city.strip()

    if not 2 <= len(city) <= 100:

        raise ValueError(
            "City name must contain "
            "2 to 100 characters."
        )

    if not any(
        character.isalpha()
        for character in city
    ):

        raise ValueError(
            "City name must contain letters."
        )

    if any(
        ord(character) < 32
        or ord(character) == 127
        for character in city
    ):

        raise ValueError(
            "City name contains invalid characters."
        )

    return city


def format_weather_error(
    error_type,
    message
):

    return {
        "status": "error",
        "tool": "weather",
        "error_type": error_type,
        "message": message,
        "data": None
    }


def search_city(
    city,
    country_code=None
):

    city = validate_city_name(city)

    params = {
        "name": city,
        "count": 5,
        "language": "en",
        "format": "json"
    }

    if country_code is not None:

        if (
            not isinstance(country_code, str)
            or len(country_code) != 2
            or not country_code.isascii()
            or not country_code.isalpha()
        ):

            raise ValueError(
                "Invalid country code."
            )

        params["countryCode"] = (
            country_code.upper()
        )

    result = execute_request_with_retry(
        method="GET",
        url=GEOCODING_API_URL,
        params=params
    )

    if result["status"] != "success":

        return result

    data = result.get("data")

    if not isinstance(data, dict):

        return format_weather_error(
            "invalid_response",
            "Invalid geocoding response."
        )

    locations = data.get("results", [])

    if not isinstance(locations, list):

        return format_weather_error(
            "invalid_response",
            "Invalid city search results."
        )

    cities = []

    for location in locations:

        if not isinstance(location, dict):

            continue

        latitude = location.get("latitude")
        longitude = location.get("longitude")

        if (
            type(latitude) not in (int, float)
            or type(longitude) not in (int, float)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):

            continue

        cities.append({
            "city": location.get("name"),
            "state": location.get("admin1"),
            "country": location.get("country"),
            "country_code": location.get(
                "country_code"
            ),
            "latitude": latitude,
            "longitude": longitude,
            "timezone": location.get("timezone")
        })

    if not cities:

        return format_weather_error(
            "city_not_found",
            "No matching city was found."
        )

    return {
        "status": "success",
        "tool": "city_search",
        "total_results": len(cities),
        "data": cities
    }


def get_weather_by_coordinates(
    latitude,
    longitude
):

    if (
        type(latitude) not in (int, float)
        or not math.isfinite(latitude)
        or not -90 <= latitude <= 90
    ):

        raise ValueError(
            "Invalid latitude."
        )

    if (
        type(longitude) not in (int, float)
        or not math.isfinite(longitude)
        or not -180 <= longitude <= 180
    ):

        raise ValueError(
            "Invalid longitude."
        )

    params = {
        "latitude": latitude,
        "longitude": longitude,

        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "weather_code,"
            "wind_speed_10m,"
            "is_day"
        ),

        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "timezone": "auto"
    }

    result = execute_request_with_retry(
        method="GET",
        url=WEATHER_API_URL,
        params=params
    )

    if result["status"] != "success":

        return result

    data = result.get("data")

    if not isinstance(data, dict):

        return format_weather_error(
            "invalid_response",
            "Invalid weather API response."
        )

    current = data.get("current")

    if not isinstance(current, dict):

        return format_weather_error(
            "weather_unavailable",
            "Current weather data is unavailable."
        )

    weather_code = current.get("weather_code")

    if type(weather_code) is not int:

        weather_code = None

    return {
        "status": "success",

        "tool": "weather",

        "source": "Open-Meteo",

        "data": {
            "latitude": latitude,
            "longitude": longitude,

            "temperature_celsius": current.get(
                "temperature_2m"
            ),

            "feels_like_celsius": current.get(
                "apparent_temperature"
            ),

            "humidity_percent": current.get(
                "relative_humidity_2m"
            ),

            "wind_speed_kmh": current.get(
                "wind_speed_10m"
            ),

            "weather_code": weather_code,

            "weather_condition": WEATHER_CODES.get(
                weather_code,
                "Unknown weather condition"
            ),

            "is_day": current.get("is_day"),

            "weather_time": current.get("time"),

            "timezone": data.get("timezone")
        },

        "metadata": result.get("metadata", {}),

        "attempts": result.get("attempts", 1)
    }


def get_current_weather(
    city,
    country_code=None
):

    city_result = search_city(
        city,
        country_code=country_code
    )

    if city_result["status"] != "success":

        return city_result

    location = city_result["data"][0]

    weather_result = get_weather_by_coordinates(
        latitude=location["latitude"],
        longitude=location["longitude"]
    )

    if weather_result["status"] != "success":

        return weather_result

    weather_result["location"] = location

    weather_result["location_candidates"] = (
        city_result["data"]
    )

    weather_result["message"] = (
        "Current weather retrieved successfully."
    )

    return weather_result
