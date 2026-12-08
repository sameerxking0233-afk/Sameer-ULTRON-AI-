def retry_delay(response, attempt: int) -> float:
    try:
        return min(float(response.headers.get("retry-after", "")), 10.0)
    except ValueError:
        return float(2 ** attempt)
