class LLMError(Exception):
    def __init__(self, message: str, code: str = "LLM_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class LLMUnavailableError(LLMError):
    def __init__(self, message: str = "LLM provider unavailable") -> None:
        super().__init__(message, code="LLM_UNAVAILABLE")


class LLMResponseError(LLMError):
    def __init__(self, message: str = "LLM returned invalid response") -> None:
        super().__init__(message, code="LLM_INVALID_RESPONSE")
