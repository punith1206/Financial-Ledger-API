from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, Field

API_DESCRIPTION = """
Digital wallet backend with a tamper-evident, double-entry ledger.

* All money is an **integer in minor units** (paise / cents). Floats are rejected.
* `POST /v1/transfers` and `POST /v1/transfers/{id}/reversal` **require** an
  `Idempotency-Key` header. Retrying with the same key and the same request returns the
  original response with `Idempotent-Replayed: true`.
* Every error is JSON: `{"code": "...", "message": "..."}`.
* Only `/v1/admin/reconciliation` needs a credential (`X-Admin-Token`).
"""

TAGS_METADATA = [
    {"name": "system", "description": "Liveness check."},
    {"name": "users", "description": "FR-1: create users."},
    {"name": "wallets", "description": "FR-1: wallets, balances and ledger entries."},
    {"name": "transfers", "description": "FR-2 to FR-4: idempotent transfers and reversals."},
    {"name": "admin", "description": "FR-5: ledger reconciliation (admin token)."},
]


class ErrorResponse(BaseModel):
    code: str = Field(description="Machine-readable error code.", examples=["BAD_REQUEST"])
    message: str = Field(description="Human-readable explanation.")


_ERROR_DESCRIPTIONS = {
    400: "Malformed input (bad ID, amount, header, query or body).",
    401: "Missing or wrong admin token.",
    404: "Resource not found.",
    409: "Conflict (duplicate email, duplicate wallet, or transfer already reversed).",
    422: "Request is well-formed but invalid (e.g. INSUFFICIENT_FUNDS, "
    "IDEMPOTENCY_KEY_REUSED, CURRENCY_MISMATCH, unsupported currency).",
    503: "Database busy. Retry after the delay in the Retry-After header.",
}


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    responses: dict[int | str, dict[str, Any]] = {}
    for status_code in status_codes:
        response: dict[str, Any] = {
            "model": ErrorResponse,
            "description": _ERROR_DESCRIPTIONS[status_code],
        }
        if status_code == 503:
            response["headers"] = {
                "Retry-After": {"description": "Seconds to wait.", "schema": {"type": "string"}}
            }
        responses[status_code] = response
    return responses


REPLAY_HEADER: dict[str, Any] = {
    "Idempotent-Replayed": {
        "description": "Present and `true` when this is a replay of an earlier request "
        "with the same Idempotency-Key.",
        "schema": {"type": "string", "enum": ["true"]},
    }
}

_REQUIRED_HEADERS = {"Idempotency-Key", "X-Admin-Token"}


def install_openapi(app: FastAPI) -> None:
    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=API_DESCRIPTION.strip(),
            routes=app.routes,
            tags=TAGS_METADATA,
        )
        for operations in schema["paths"].values():
            for operation in operations.values():
                # FastAPI's default 422 describes its own validation error shape. This API
                # returns 400 {code, message} for malformed input, so drop the default.
                response_422 = operation["responses"].get("422", {})
                ref = (
                    response_422.get("content", {}).get("application/json", {}).get("schema", {})
                )
                if ref.get("$ref", "").endswith("/HTTPValidationError"):
                    del operation["responses"]["422"]
                for parameter in operation.get("parameters", []):
                    if parameter["in"] == "header" and parameter["name"] in _REQUIRED_HEADERS:
                        parameter["required"] = True
                        parameter_schema = parameter.get("schema", {})
                        if "anyOf" in parameter_schema:
                            parameter_schema.pop("anyOf")
                            parameter_schema["type"] = "string"
        components = schema.get("components", {}).get("schemas", {})
        components.pop("HTTPValidationError", None)
        components.pop("ValidationError", None)
        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]