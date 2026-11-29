from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query, Request
from pydantic import BaseModel, Field, StrictInt

from app.api.openapi import error_responses
from app.config import MAX_AMOUNT_MINOR, SUPPORTED_CURRENCIES
from app.persistence.repositories.wallet_repository import WalletRecord
from app.services.wallet_service import WalletService

router = APIRouter(prefix="/wallets", tags=["wallets"])


class CreateWalletRequest(BaseModel):
    user_id: str = Field(
        description="UUID of an existing user.",
        json_schema_extra={"format": "uuid"},
    )
    currency: str = Field(
        description="Supported currency code.",
        examples=["INR"],
        json_schema_extra={"enum": list(SUPPORTED_CURRENCIES)},
    )
    opening_balance_minor: StrictInt = Field(
        default=0,
        description="Opening balance in minor units (0 to 1,000,000,000,000). "
        "A non-zero value is recorded as an opening ledger transaction.",
        examples=[100000],
        json_schema_extra={"minimum": 0, "maximum": MAX_AMOUNT_MINOR},
    )


class WalletResponse(BaseModel):
    id: str = Field(json_schema_extra={"format": "uuid"})
    user_id: str = Field(json_schema_extra={"format": "uuid"})
    currency: str = Field(json_schema_extra={"enum": list(SUPPORTED_CURRENCIES)})
    balance_minor: int
    created_at: str = Field(json_schema_extra={"format": "date-time"})


class LedgerEntryResponse(BaseModel):
    seq: int = Field(ge=1)
    transaction_id: str = Field(json_schema_extra={"format": "uuid"})
    wallet_id: str = Field(json_schema_extra={"format": "uuid"})
    direction: Literal["DEBIT", "CREDIT"]
    amount_minor: int
    currency: str
    created_at: str = Field(json_schema_extra={"format": "date-time"})
    prev_hash: str
    entry_hash: str


class WalletEntriesResponse(BaseModel):
    wallet_id: str = Field(json_schema_extra={"format": "uuid"})
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    entries: list[LedgerEntryResponse]


def _to_wallet_response(wallet: WalletRecord) -> WalletResponse:
    return WalletResponse(
        id=wallet.id,
        user_id=wallet.user_id,
        currency=wallet.currency,
        balance_minor=wallet.balance_minor,
        created_at=wallet.created_at,
    )


def _service(request: Request) -> WalletService:
    return WalletService(
        db_provider=request.app.state.db_provider,
        clock_provider=request.app.state.clock_provider,
        id_provider=request.app.state.id_provider,
        settings=request.app.state.settings,
    )


@router.post(
    "",
    response_model=WalletResponse,
    status_code=201,
    summary="Create a wallet",
    description="One wallet per user and currency.",
    responses=error_responses(400, 404, 409, 422, 503),
)
def create_wallet_endpoint(payload: CreateWalletRequest, request: Request) -> WalletResponse:
    wallet = _service(request).create_wallet(
        user_id=payload.user_id,
        currency=payload.currency,
        opening_balance_minor=payload.opening_balance_minor,
    )
    return _to_wallet_response(wallet)


@router.get(
    "/{wallet_id}",
    response_model=WalletResponse,
    summary="Get a wallet and its balance",
    responses=error_responses(400, 404, 503),
)
def get_wallet_endpoint(
    wallet_id: Annotated[
        str,
        Path(description="UUID of the wallet.", json_schema_extra={"format": "uuid"}),
    ],
    request: Request,
) -> WalletResponse:
    wallet = _service(request).get_wallet(wallet_id)
    return _to_wallet_response(wallet)


@router.get(
    "/{wallet_id}/entries",
    response_model=WalletEntriesResponse,
    summary="List ledger entries of a wallet",
    description="Newest first. At most 100 per request.",
    responses=error_responses(400, 404, 503),
)
def get_wallet_entries_endpoint(
    wallet_id: Annotated[
        str,
        Path(description="UUID of the wallet.", json_schema_extra={"format": "uuid"}),
    ],
    request: Request,
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> WalletEntriesResponse:
    entries = _service(request).get_wallet_entries(wallet_id, limit=limit, offset=offset)
    return WalletEntriesResponse(
        wallet_id=wallet_id,
        limit=limit,
        offset=offset,
        entries=[
            LedgerEntryResponse(
                seq=e.seq,
                transaction_id=e.transaction_id,
                wallet_id=e.wallet_id,
                direction=e.direction,
                amount_minor=e.amount_minor,
                currency=e.currency,
                created_at=e.created_at,
                prev_hash=e.prev_hash,
                entry_hash=e.entry_hash,
            )
            for e in entries
        ],
    )