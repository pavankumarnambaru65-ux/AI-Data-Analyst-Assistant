
import unittest
import httpx

from unittest.mock import patch

from tools.http_client import (
    validate_api_url,
    validate_http_method,
    validate_timeout
)

from tools.api_request_tools import (
    validate_request_endpoint,
    validate_query_parameters,
    validate_json_payload
)

from tools.api_auth_tools import (
    build_auth_headers,
    mask_sensitive_headers,
    validate_custom_headers
)

from tools.api_response_tools import (
    process_api_response,
    extract_nested_value
)

from tools.api_error_tools import (
    classify_api_error,
    should_retry_request,
    calculate_retry_delay,
    execute_request_with_retry
)

from tools.weather_tools import (
    get_current_weather
)

from tools.currency_tools import (
    convert_currency
)

from tools.external_api_engine import (
    execute_external_tool,
    get_available_external_tools
)


class TestExternalAPITools(unittest.TestCase):

    # TC01 - HTTP URL validation

    def test_api_url_validation(self):

        valid_url = (
            "https://api.open-meteo.com/v1/forecast"
        )

        self.assertEqual(
            validate_api_url(valid_url),
            valid_url
        )

        invalid_urls = [
            "http://api.open-meteo.com/v1/forecast",
            "https://localhost/test",
            "https://127.0.0.1/test",
            "https://example.com/test",
            "https://user:pass@api.open-meteo.com/test"
        ]

        for url in invalid_urls:

            with self.subTest(url=url):

                with self.assertRaises(ValueError):

                    validate_api_url(url)


    # TC02 - HTTP method and timeout

    def test_http_method_and_timeout(self):

        self.assertEqual(
            validate_http_method("get"),
            "GET"
        )

        self.assertEqual(
            validate_timeout(15),
            15.0
        )

        with self.assertRaises(ValueError):

            validate_http_method("INVALID")

        for timeout in [0, -1, 100, float("inf")]:

            with self.subTest(timeout=timeout):

                with self.assertRaises(ValueError):

                    validate_timeout(timeout)


    # TC03 - Request validation

    def test_request_validation(self):

        url = (
            "https://jsonplaceholder.typicode.com/posts"
        )

        method, validated_url = (
            validate_request_endpoint("GET", url)
        )

        self.assertEqual(method, "GET")

        self.assertEqual(validated_url, url)

        self.assertEqual(
            validate_query_parameters(
                {"city": "Hyderabad"}
            ),
            {"city": "Hyderabad"}
        )

        self.assertIsInstance(
            validate_json_payload(
                {"name": "Pavan"}
            ),
            bytes
        )

        with self.assertRaises(ValueError):

            validate_request_endpoint(
                "DELETE",
                url
            )

        with self.assertRaises(ValueError):

            validate_request_endpoint(
                "GET",
                "https://api.open-meteo.com/private"
            )

        with self.assertRaises(ValueError):

            validate_query_parameters(
                {"city": ["Hyderabad"]}
            )


    # TC04 - Authentication and headers

    def test_authentication_and_headers(self):

        headers = build_auth_headers(
            auth_type="bearer",
            access_token="sample-token"
        )

        self.assertEqual(
            headers["Authorization"],
            "Bearer sample-token"
        )

        masked_headers = mask_sensitive_headers(
            headers
        )

        self.assertEqual(
            masked_headers["Authorization"],
            "***BOUNTY REBEL***"
        )

        self.assertEqual(
            validate_custom_headers(
                {"Accept": "application/json"}
            ),
            {"accept": "application/json"}
        )

        with self.assertRaises(ValueError):

            validate_custom_headers(
                {"Authorization": "invalid-token"}
            )


    # TC05 - JSON response processing

    def test_json_response_processing(self):

        request = httpx.Request(
            "GET",
            "https://api.example.com/weather"
        )

        response = httpx.Response(
            status_code=200,
            json={
                "city": "Hyderabad",
                "temperature": 28
            },
            request=request
        )

        result = process_api_response(response)

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["response_type"],
            "json"
        )

        self.assertEqual(
            result["data"]["temperature"],
            28
        )

        self.assertEqual(
            result["metadata"]["status_code"],
            200
        )

        invalid_response = httpx.Response(
            200,
            content=b"invalid json",
            headers={
                "Content-Type": "application/json"
            },
            request=request
        )

        with self.assertRaises(ValueError):

            process_api_response(
                invalid_response
            )


    # TC06 - Nested JSON extraction

    def test_nested_json_extraction(self):

        data = {
            "employee": {
                "name": "Pavan",
                "department": "IT"
            },

            "salaries": [
                {"amount": 50000},
                {"amount": 60000}
            ]
        }

        self.assertEqual(
            extract_nested_value(
                data,
                "employee.name"
            ),
            "Pavan"
        )

        self.assertEqual(
            extract_nested_value(
                data,
                "salaries.1.amount"
            ),
            60000
        )

        self.assertEqual(
            extract_nested_value(
                data,
                "employee.age",
                "Not available"
            ),
            "Not available"
        )


    # TC07 - API error classification

    def test_api_error_classification(self):

        timeout_error = httpx.ReadTimeout(
            "Simulated timeout"
        )

        result = classify_api_error(
            timeout_error
        )

        self.assertEqual(
            result["error_type"],
            "timeout_error"
        )

        self.assertTrue(
            result["retryable"]
        )

        request = httpx.Request(
            "GET",
            "https://api.example.com"
        )

        response = httpx.Response(
            429,
            request=request
        )

        error = httpx.HTTPStatusError(
            "Rate limit exceeded",
            request=request,
            response=response
        )

        result = classify_api_error(error)

        self.assertEqual(
            result["error_type"],
            "rate_limit_error"
        )

        self.assertEqual(
            result["status_code"],
            429
        )


    # TC08 - Retry execution

    @patch("tools.api_error_tools.time.sleep")
    @patch("tools.api_error_tools.execute_api_request")

    def test_retry_execution(
        self,
        mock_request,
        mock_sleep
    ):

        url = (
            "https://api.open-meteo.com/v1/forecast"
        )

        request = httpx.Request(
            "GET",
            url
        )

        successful_response = httpx.Response(
            200,
            json={"temperature": 28},
            request=request
        )

        mock_request.side_effect = [
            httpx.ReadTimeout("Simulated timeout"),
            successful_response
        ]

        result = execute_request_with_retry(
            method="GET",
            url=url,
            max_retries=2
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["attempts"],
            2
        )

        self.assertEqual(
            result["retries_performed"],
            1
        )

        self.assertEqual(
            mock_request.call_count,
            2
        )

        mock_sleep.assert_called_once()


    # TC09 - Safe retry policy

    @patch("tools.api_error_tools.time.sleep")
    @patch("tools.api_error_tools.execute_api_request")

    def test_safe_retry_policy(
        self,
        mock_request,
        mock_sleep
    ):

        error = httpx.ReadTimeout(
            "Simulated timeout"
        )

        details = classify_api_error(error)

        self.assertTrue(
            should_retry_request(
                "GET", details, 0, 2
            )
        )

        self.assertFalse(
            should_retry_request(
                "POST", details, 0, 2
            )
        )

        self.assertFalse(
            should_retry_request(
                "GET", details, 2, 2
            )
        )

        self.assertIsNone(
            calculate_retry_delay(
                0,
                retry_after=60
            )
        )

        mock_request.side_effect = error

        result = execute_request_with_retry(
            method="POST",
            url=(
                "https://jsonplaceholder.typicode.com/posts"
            ),
            json_body={"title": "Test"},
            max_retries=2
        )

        self.assertEqual(
            result["status"],
            "error"
        )

        self.assertEqual(
            result["attempts"],
            1
        )

        mock_request.assert_called_once()

        mock_sleep.assert_not_called()


    # TC10 - Weather retrieval

    @patch(
        "tools.weather_tools.execute_request_with_retry"
    )

    def test_weather_retrieval(
        self,
        mock_api
    ):

        mock_api.side_effect = [
            {
                "status": "success",

                "data": {
                    "results": [
                        {
                            "name": "Hyderabad",
                            "admin1": "Telangana",
                            "country": "India",
                            "country_code": "IN",
                            "latitude": 17.385,
                            "longitude": 78.487,
                            "timezone": "Asia/Kolkata"
                        }
                    ]
                }
            },

            {
                "status": "success",

                "data": {
                    "timezone": "Asia/Kolkata",

                    "current": {
                        "temperature_2m": 28,
                        "relative_humidity_2m": 65,
                        "apparent_temperature": 30,
                        "weather_code": 2,
                        "wind_speed_10m": 12,
                        "is_day": 1,
                        "time": "2026-12-29T12:00"
                    }
                }
            }
        ]

        result = get_current_weather(
            "Hyderabad",
            "IN"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["location"]["city"],
            "Hyderabad"
        )

        self.assertEqual(
            result["data"]["temperature_celsius"],
            28
        )

        self.assertEqual(
            result["data"]["weather_condition"],
            "Partly cloudy"
        )

        self.assertEqual(
            mock_api.call_count,
            2
        )


    # TC11 - Currency conversion

    @patch(
        "tools.currency_tools.execute_request_with_retry"
    )

    def test_currency_conversion(
        self,
        mock_api
    ):

        mock_api.return_value = {
            "status": "success",

            "data": {
                "base": "USD",
                "date": "2026-12-29",

                "rates": {
                    "INR": 85.0
                }
            }
        }

        result = convert_currency(
            100,
            "USD",
            "INR"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["data"]["converted_amount"],
            8500.0
        )

        mock_api.assert_called_once()

        mock_api.reset_mock()

        same_currency = convert_currency(
            500,
            "INR",
            "INR"
        )

        self.assertEqual(
            same_currency["data"]["converted_amount"],
            500.0
        )

        mock_api.assert_not_called()

        with self.assertRaises(ValueError):

            convert_currency(
                -100,
                "USD",
                "INR"
            )


    # TC12 - Unified external API engine

    def test_unified_external_api_engine(self):

        available_tools = (
            get_available_external_tools()
        )

        self.assertEqual(
            available_tools["total_tools"],
            6
        )

        result = execute_external_tool(
            "currency",
            {
                "amount": 500,
                "base_currency": "INR",
                "target_currency": "INR"
            }
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["tool_name"],
            "currency_conversion"
        )

        self.assertTrue(
            result["execution_successful"]
        )

        invalid_tool = execute_external_tool(
            "unknown_tool"
        )

        self.assertEqual(
            invalid_tool["status"],
            "error"
        )

        missing_parameters = (
            execute_external_tool(
                "weather",
                {}
            )
        )

        self.assertEqual(
            missing_parameters["error_type"],
            "validation_error"
        )

        unknown_parameters = (
            execute_external_tool(
                "weather",
                {
                    "city": "Hyderabad",
                    "api_key": "sample-key"
                }
            )
        )

        self.assertEqual(
            unknown_parameters["status"],
            "error"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
