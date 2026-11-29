import hmac
from typing import Literal

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel

from app.api.openapi import error_responses
from app.errors import AppError
from app.services.reconciliation_service import ReconciliationService

router = APIRouter(prefix="/admin", tags=["admin"])


class ReconciliationProblemResponse(BaseModel):
    code: str
    message: str
    wallet_id: str | None = None
    transaction_id: str | None = None
    entry_seq: int | None = None
    currency: str | None = None
    expected: int | str | None = None
    actual: int | str | None = None


class ReconciliationResponse(BaseModel):
    status: Literal["PASS", "FAIL"]
    wallets_checked: int
    entries_checked: int
    problems: list[ReconciliationProblemResponse]


@router.get(
    "/reconciliation",
    response_model=ReconciliationResponse,
    summary="Reconcile the ledger",
    description="Read-only. Checks debits = credits, wallet balances vs ledger sums, and "
    "the hash chain. Returns PASS or FAIL with a list of problems.",
    responses=error_responses(401, 503),
)
def get_reconciliation_endpoint(
    request: Request,
    admin_token: str | None = Header(
        default=None, alias="X-Admin-Token", description="Required. The server's admin token."
    ),
) -> ReconciliationResponse:
    configured_token = request.app.state.settings.admin_token
    if (
        configured_token is None
        or admin_token is None
        or not hmac.compare_digest(
            admin_token.encode("utf-8"), configured_token.encode("utf-8")
        )
    ):
        raise AppError(401, "UNAUTHORIZED", "Missing or invalid admin token.")

    report = ReconciliationService(request.app.state.db_provider).reconcile()
    return ReconciliationResponse(
        status=report.status,
        wallets_checked=report.wallets_checked,
        entries_checked=report.entries_checked,
        problems=[
            ReconciliationProblemResponse(
                code=problem.code,
                message=problem.message,
                wallet_id=problem.wallet_id,
                transaction_id=problem.transaction_id,
                entry_seq=problem.entry_seq,
                currency=problem.currency,
                expected=problem.expected,
                actual=problem.actual,
            )
            for problem in report.problems
        ],
    )