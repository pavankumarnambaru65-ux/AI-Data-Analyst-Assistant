
import re
import math

from decimal import Decimal, ROUND_HALF_UP

from tools.api_error_tools import (
    execute_request_with_retry
)


CURRENCY_API_URL = (
    "https://api.frankfurter.dev/v1/latest"
)


MAX_CONVERSION_AMOUNT = 1_000_000_000


SUPPORTED_CURRENCIES = {
    "USD", "INR", "EUR", "GBP",
    "JPY", "AUD", "CAD", "CHF",
    "CNY", "SGD", "HKD", "NZD",
    "SEK", "NOK", "DKK", "PLN",
    "ZAR", "BRL", "MXN", "KRW",
    "THB", "IDR", "MYR", "PHP",
    "TRY", "CZK", "HUF", "ILS",
    "ISK", "RON"
}


def validate_currency_code(currency):

    if not isinstance(currency, str):

        raise ValueError(
            "Currency code must be a string."
        )

    currency = currency.strip().upper()

    if not re.fullmatch(
        r"[A-Z]{3}",
        currency
    ):

        raise ValueError(
            "Currency code must contain "
            "three English letters."
        )

    if currency not in SUPPORTED_CURRENCIES:

        raise ValueError(
            "Currency is not currently supported."
        )

    return currency


def validate_conversion_amount(amount):

    if type(amount) not in (int, float):

        raise ValueError(
            "Amount must be a number."
        )

    if not 0 <= amount <= MAX_CONVERSION_AMOUNT:

        raise ValueError(
            "Amount is outside the allowed range."
        )

    if not math.isfinite(amount):

        raise ValueError(
            "Amount must be finite."
        )

    return Decimal(str(amount))


def get_exchange_rate(
    base_currency,
    target_currency
):

    base_currency = validate_currency_code(
        base_currency
    )

    target_currency = validate_currency_code(
        target_currency
    )

    if base_currency == target_currency:

        return {
            "status": "success",
            "tool": "exchange_rate",
            "source": "identity_conversion",

            "data": {
                "base_currency": base_currency,
                "target_currency": target_currency,
                "exchange_rate": 1.0,
                "rate_date": None
            }
        }

    params = {
        "base": base_currency,
        "symbols": target_currency
    }

    result = execute_request_with_retry(
        method="GET",
        url=CURRENCY_API_URL,
        params=params
    )

    if result["status"] != "success":

        return result

    data = result.get("data")

    if not isinstance(data, dict):

        return {
            "status": "error",
            "error_type": "invalid_response",
            "message": "Invalid currency API response.",
            "data": None
        }

    rates = data.get("rates", {})

    if not isinstance(rates, dict):

        rates = {}

    exchange_rate = rates.get(
        target_currency
    )

    if (
        data.get("base") != base_currency
        or type(exchange_rate) not in (int, float)
        or not math.isfinite(exchange_rate)
        or exchange_rate <= 0
    ):

        return {
            "status": "error",
            "error_type": "rate_unavailable",
            "message": "Exchange rate is unavailable.",
            "data": None
        }

    return {
        "status": "success",

        "tool": "exchange_rate",

        "source": "Frankfurter",

        "data": {
            "base_currency": base_currency,
            "target_currency": target_currency,
            "exchange_rate": exchange_rate,
            "rate_date": data.get("date")
        },

        "metadata": result.get("metadata", {}),

        "attempts": result.get("attempts", 1)
    }


def convert_currency(
    amount,
    base_currency,
    target_currency
):

    amount_decimal = validate_conversion_amount(
        amount
    )

    rate_result = get_exchange_rate(
        base_currency,
        target_currency
    )

    if rate_result["status"] != "success":

        return rate_result

    rate_data = rate_result["data"]

    exchange_rate = Decimal(
        str(rate_data["exchange_rate"])
    )

    converted_amount = (
        amount_decimal * exchange_rate
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return {
        "status": "success",

        "tool": "currency_conversion",

        "source": rate_result["source"],

        "data": {
            "original_amount": float(
                amount_decimal
            ),

            "base_currency": rate_data[
                "base_currency"
            ],

            "target_currency": rate_data[
                "target_currency"
            ],

            "exchange_rate": float(
                exchange_rate
            ),

            "converted_amount": float(
                converted_amount
            ),

            "rate_date": rate_data[
                "rate_date"
            ]
        },

        "metadata": rate_result.get(
            "metadata",
            {}
        ),

        "message": (
            "Currency converted successfully."
        )
    }


def get_supported_currencies():

    return {
        "status": "success",

        "total_currencies": len(
            SUPPORTED_CURRENCIES
        ),

        "currencies": sorted(
            SUPPORTED_CURRENCIES
        )
    }
