from fastapi import APIRouter, Header, Request, Response
from pydantic import BaseModel, StrictInt

from app.domain.rules import validate_idempotency_key
from app.services.reversal_service import ReversalService
from app.services.transfer_service import TransferService

router = APIRouter(prefix="/transfers", tags=["transfers"])


class CreateTransferRequest(BaseModel):
    source_wallet_id: str
    destination_wallet_id: str
    amount_minor: StrictInt
    currency: str


class TransferEntryResponse(BaseModel):
    seq: int
    transaction_id: str
    wallet_id: str
    direction: str
    amount_minor: int
    currency: str
    created_at: str
    prev_hash: str
    entry_hash: str


class TransferResponse(BaseModel):
    id: str
    type: str
    source_wallet_id: str
    destination_wallet_id: str
    amount_minor: int
    currency: str
    created_at: str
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


@router.post("", response_model=TransferResponse, status_code=201)
def create_transfer_endpoint(
    payload: CreateTransferRequest,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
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


@router.get("/{transfer_id}", response_model=TransferResponse)
def get_transfer_endpoint(transfer_id: str, request: Request) -> TransferResponse:
    body = _service(request).get_transfer(transfer_id)
    return TransferResponse.model_validate(body)


@router.post(
    "/{transfer_id}/reversal",
    response_model=TransferResponse,
    status_code=201,
)
def reverse_transfer_endpoint(
    transfer_id: str,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> TransferResponse:
    key = validate_idempotency_key(idempotency_key)
    status_code, body, replayed = _reversal_service(request).create_reversal(transfer_id, key)
    if replayed:
        response.headers["Idempotent-Replayed"] = "true"
    response.status_code = status_code
    return TransferResponse.model_validate(body)