"""LLM candidate evaluation errors."""


class LLMEvaluationError(Exception):
    def __init__(self, message: str, code: str = "LLM_EVALUATION_FAILED") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class EvidenceValidationError(LLMEvaluationError):
    def __init__(self, message: str = "Evidence failed validation") -> None:
        super().__init__(message, code="EVIDENCE_VALIDATION_FAILED")
