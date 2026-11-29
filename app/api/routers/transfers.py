from typing import Annotated, Literal

from fastapi import APIRouter, Header, Path, Request, Response
from pydantic import BaseModel, Field, StrictInt

from app.api.openapi import REPLAY_HEADER, error_responses
from app.domain.rules import validate_idempotency_key
from app.services.reversal_service import ReversalService
from app.services.transfer_service import TransferService

router = APIRouter(prefix="/transfers", tags=["transfers"])


class CreateTransferRequest(BaseModel):
    source_wallet_id: str = Field(
        description="UUID of the wallet to debit.",
        json_schema_extra={"format": "uuid"},
    )
    destination_wallet_id: str = Field(
        description="UUID of the wallet to credit.",
        json_schema_extra={"format": "uuid"},
    )
    amount_minor: StrictInt = Field(
        description="Positive integer in minor units, at most 1,000,000,000,000.",
        examples=[2500],
        json_schema_extra={"minimum": 1, "maximum": 1_000_000_000_000},
    )
    currency: str = Field(
        description="Must match both wallets.",
        examples=["INR"],
        json_schema_extra={"enum": ["INR", "USD"]},
    )


class TransferEntryResponse(BaseModel):
    seq: int = Field(ge=1)
    transaction_id: str = Field(json_schema_extra={"format": "uuid"})
    wallet_id: str = Field(json_schema_extra={"format": "uuid"})
    direction: Literal["DEBIT", "CREDIT"]
    amount_minor: int
    currency: str
    created_at: str = Field(json_schema_extra={"format": "date-time"})
    prev_hash: str
    entry_hash: str


class TransferResponse(BaseModel):
    id: str = Field(json_schema_extra={"format": "uuid"})
    type: Literal["transfer", "reversal"]
    source_wallet_id: str = Field(json_schema_extra={"format": "uuid"})
    destination_wallet_id: str = Field(json_schema_extra={"format": "uuid"})
    amount_minor: int
    currency: str
    created_at: str = Field(json_schema_extra={"format": "date-time"})
    entries: list[TransferEntryResponse]


def _service(request: Request) -> TransferService:
    return TransferService(
        db_provider=request.app.state.db_provider,
        clock_provider=request.app.state.clock_provider,
        id_provider=request.app.state.id_provider,
        settings=request.app.state.settings,
    )


def _reversal_service(request: Request) -> ReversalService:
    return ReversalService(
        db_provider=request.app.state.db_provider,
        clock_provider=request.app.state.clock_provider,
        id_provider=request.app.state.id_provider,
    )


_KEY_DESCRIPTION = (
    "Required. 1-64 characters: letters, digits, hyphen, underscore. "
    "Reuse the same key to retry the same request."
)


@router.post(
    "",
    response_model=TransferResponse,
    status_code=201,
    summary="Transfer money between two wallets",
    description="Idempotent. Same key + same request replays the stored response; "
    "same key + different request returns 422 IDEMPOTENCY_KEY_REUSED.",
    responses={
        **error_responses(400, 404, 422, 503),
        201: {"description": "Transfer created (or replayed).", "headers": REPLAY_HEADER},
    },
)
def create_transfer_endpoint(
    payload: CreateTransferRequest,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(
        default=None, alias="Idempotency-Key", description=_KEY_DESCRIPTION
    ),
) -> TransferResponse:
    key = validate_idempotency_key(idempotency_key)
    status_code, body, replayed = _service(request).create_transfer(
        idempotency_key=key,
        source_wallet_id=payload.source_wallet_id,
        destination_wallet_id=payload.destination_wallet_id,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
    )
    if replayed:
        response.headers["Idempotent-Replayed"] = "true"
    response.status_code = status_code
    return TransferResponse.model_validate(body)


@router.get(
    "/{transfer_id}",
    response_model=TransferResponse,
    summary="Get a transfer with its ledger entries",
    responses=error_responses(400, 404, 503),
)
def get_transfer_endpoint(
    transfer_id: Annotated[
        str,
        Path(description="UUID of the transfer.", json_schema_extra={"format": "uuid"}),
    ],
    request: Request,
) -> TransferResponse:
    body = _service(request).get_transfer(transfer_id)
    return TransferResponse.model_validate(body)


@router.post(
    "/{transfer_id}/reversal",
    response_model=TransferResponse,
    status_code=201,
    summary="Reverse a transfer",
    description="Adds a new reversal transaction with debit and credit swapped. "
    "A transfer can be reversed once, in full.",
    responses={
        **error_responses(400, 404, 409, 422, 503),
        201: {"description": "Reversal created (or replayed).", "headers": REPLAY_HEADER},
    },
)
def reverse_transfer_endpoint(
    transfer_id: Annotated[
        str,
        Path(description="UUID of the transfer to reverse.", json_schema_extra={"format": "uuid"}),
    ],
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(
        default=None, alias="Idempotency-Key", description=_KEY_DESCRIPTION
    ),
) -> TransferResponse:
    key = validate_idempotency_key(idempotency_key)
    status_code, body, replayed = _reversal_service(request).create_reversal(transfer_id, key)
    if replayed:
        response.headers["Idempotent-Replayed"] = "true"
    response.status_code = status_code
    return TransferResponse.model_validate(body)