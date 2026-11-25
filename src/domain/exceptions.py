from typing import Any

class JupiterApiError(RuntimeError):
    def __init__(self, status_code: int, body: Any):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Jupiter API error {status_code}: {body}")