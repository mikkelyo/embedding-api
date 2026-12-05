"""User-facing strings, kept out of the code that emits them."""


class StaticMessages:
    """Messages returned to callers or written to logs."""

    HEALTH_OK: str = "OK"
    INVALID_API_KEY: str = "The supplied API key is not valid."
    INVALID_PAYLOAD: str = "The request payload is invalid."
    UNEXPECTED_ERROR: str = "An unexpected error occurred."
