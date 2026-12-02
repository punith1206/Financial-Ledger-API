from __future__ import annotations

import os
import uuid
from typing import Any
from urllib.parse import quote

import requests
import streamlit as st


class ApiError(Exception):
    pass


def api_request(
    base_url: str,
    method: str,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    params: dict[str, int] | None = None,
) -> Any:
    try:
        response = requests.request(
            method,
            f"{base_url.rstrip('/')}{path}",
            json=payload,
            headers=headers,
            params=params,
            timeout=10,
        )
    except requests.RequestException as exc:
        raise ApiError(f"Could not reach the API at {base_url}: {exc}") from exc

    try:
        result = response.json()
    except ValueError:
        result = response.text

    if not response.ok:
        if isinstance(result, dict):
            code = result.get("code", "API_ERROR")
            message = result.get("message", response.reason)
            detail = f"{code}: {message}"
        else:
            detail = str(result) or response.reason
        raise ApiError(f"HTTP {response.status_code} - {detail}")

    return result


def remember(record_key: str, record: dict[str, Any]) -> None:
    records = st.session_state[record_key]
    for index, existing in enumerate(records):
        if existing["id"] == record["id"]:
            records[index] = record
            return
    records.insert(0, record)


def new_idempotency_key(prefix: str) -> str:
    return f"demo-{prefix}-{uuid.uuid4().hex}"


def show_api_error(exc: ApiError) -> None:
    st.error(str(exc))


st.set_page_config(page_title="Ledger demo", page_icon="L", layout="wide")
st.title("Financial Ledger & Digital Wallet")
st.caption("A simple demonstration UI for the ledger API. Balances are shown in minor units.")

for state_key in ("users", "wallets", "transfers"):
    st.session_state.setdefault(state_key, [])

with st.sidebar:
    st.header("API connection")
    base_url = st.text_input(
        "API base URL",
        value=os.getenv("LEDGER_API_URL", "http://127.0.0.1:8000"),
        help="The FastAPI server address, without a trailing slash.",
    ).strip().rstrip("/")
    if st.button("Check API connection", use_container_width=True):
        try:
            health = api_request(base_url, "GET", "/health")
        except ApiError as exc:
            show_api_error(exc)
        else:
            st.success(f"API status: {health.get('status', 'available')}")

users_tab, transfers_tab, ledger_tab = st.tabs(
    ["Users & wallets", "Transfers", "Ledger & reconciliation"]
)

with users_tab:
    st.subheader("Create a user")
    with st.form("create_user"):
        user_name = st.text_input("Name")
        user_email = st.text_input("Email")
        create_user = st.form_submit_button("Create user")

    if create_user:
        try:
            user = api_request(
                base_url,
                "POST",
                "/v1/users",
                payload={"name": user_name, "email": user_email},
            )
        except ApiError as exc:
            show_api_error(exc)
        else:
            remember("users", user)
            st.success("User created.")
            st.json(user)

    st.divider()
    st.subheader("Create a wallet")
    if not st.session_state["users"]:
        st.info("Create a user first, then create a wallet for that user.")
    else:
        user_options = {
            f"{user['name']} ({user['email']}) - {user['id']}": user["id"]
            for user in st.session_state["users"]
        }
        with st.form("create_wallet"):
            user_label = st.selectbox(
                "User",
                options=list(user_options),
            )
            user_id = user_options[user_label]
            currency = st.selectbox("Currency", options=["INR", "USD"])
            opening_balance = st.number_input(
                "Opening balance (minor units)",
                min_value=0,
                max_value=1_000_000_000_000,
                value=0,
                step=1,
            )
            create_wallet = st.form_submit_button("Create wallet")

        if create_wallet:
            try:
                wallet = api_request(
                    base_url,
                    "POST",
                    "/v1/wallets",
                    payload={
                        "user_id": user_id,
                        "currency": currency,
                        "opening_balance_minor": opening_balance,
                    },
                )
            except ApiError as exc:
                show_api_error(exc)
            else:
                remember("wallets", wallet)
                st.success("Wallet created.")
                st.json(wallet)

    if st.session_state["wallets"]:
        st.divider()
        st.subheader("Wallets created in this demo session")
        st.caption("Use the ledger tab to refresh a wallet's current balance.")
        st.dataframe(
            [
                {
                    "Wallet ID": wallet["id"],
                    "User ID": wallet["user_id"],
                    "Currency": wallet["currency"],
                    "Balance (minor units)": wallet["balance_minor"],
                }
                for wallet in st.session_state["wallets"]
            ],
            width="stretch",
            hide_index=True,
        )

with transfers_tab:
    st.subheader("Transfer funds")
    wallets = st.session_state["wallets"]
    currencies = sorted({wallet["currency"] for wallet in wallets})

    if len(currencies) == 0:
        st.info("Create at least two wallets before making a transfer.")
    else:
        selected_currency = st.selectbox("Wallet currency", options=currencies)
        wallet_options = {
            f"{wallet['currency']} | {wallet['id']}": wallet["id"]
            for wallet in wallets
            if wallet["currency"] == selected_currency
        }
        currency_wallet_ids = list(wallet_options.values())
        if len(currency_wallet_ids) < 2:
            st.info("Create another wallet in this currency to make a transfer.")
        else:
            if st.button("Generate a new transfer key"):
                st.session_state["transfer_key"] = new_idempotency_key("transfer")
            st.session_state.setdefault("transfer_key", new_idempotency_key("transfer"))

            with st.form("create_transfer"):
                source_wallet_label = st.selectbox(
                    "From wallet",
                    options=list(wallet_options),
                    key="transfer_source",
                )
                source_wallet_id = wallet_options[source_wallet_label]
                destination_ids = [
                    wallet_id
                    for wallet_id in currency_wallet_ids
                    if wallet_id != source_wallet_id
                ]
                destination_options = {
                    label: wallet_id
                    for label, wallet_id in wallet_options.items()
                    if wallet_id in destination_ids
                }
                destination_wallet_label = st.selectbox(
                    "To wallet",
                    options=list(destination_options),
                    key="transfer_destination",
                )
                destination_wallet_id = destination_options[destination_wallet_label]
                amount_minor = st.number_input(
                    "Amount (minor units)",
                    min_value=1,
                    max_value=1_000_000_000_000,
                    value=1,
                    step=1,
                )
                transfer_key = st.text_input(
                    "Idempotency key",
                    key="transfer_key",
                    help="Reuse this key only to retry the same transfer. Generate a new key for a new transfer.",
                )
                submit_transfer = st.form_submit_button("Submit transfer")

            if submit_transfer:
                try:
                    transfer = api_request(
                        base_url,
                        "POST",
                        "/v1/transfers",
                        payload={
                            "source_wallet_id": source_wallet_id,
                            "destination_wallet_id": destination_wallet_id,
                            "amount_minor": amount_minor,
                            "currency": selected_currency,
                        },
                        headers={"Idempotency-Key": transfer_key},
                    )
                except ApiError as exc:
                    show_api_error(exc)
                else:
                    remember("transfers", transfer)
                    st.success("Transfer completed.")
                    st.json(transfer)

    st.divider()
    st.subheader("Reverse a transfer")
    reversible = [
        transfer
        for transfer in st.session_state["transfers"]
        if transfer["type"] == "transfer"
    ]
    if not reversible:
        st.info("Complete a transfer in this demo session before reversing it.")
    else:
        transfer_by_id = {transfer["id"]: transfer for transfer in reversible}
        if st.button("Generate a new reversal key"):
            st.session_state["reversal_key"] = new_idempotency_key("reversal")
        st.session_state.setdefault("reversal_key", new_idempotency_key("reversal"))

        with st.form("reverse_transfer"):
            transfer_id = st.selectbox(
                "Transfer to reverse",
                options=list(transfer_by_id),
                format_func=lambda value: (
                    f"{transfer_by_id[value]['amount_minor']} "
                    f"{transfer_by_id[value]['currency']} minor units - {value}"
                ),
            )
            reversal_key = st.text_input("Idempotency key", key="reversal_key")
            submit_reversal = st.form_submit_button("Reverse transfer")

        if submit_reversal:
            try:
                reversal = api_request(
                    base_url,
                    "POST",
                    f"/v1/transfers/{quote(transfer_id, safe='')}/reversal",
                    headers={"Idempotency-Key": reversal_key},
                )
            except ApiError as exc:
                show_api_error(exc)
            else:
                remember("transfers", reversal)
                st.success("Reversal completed.")
                st.json(reversal)

with ledger_tab:
    st.subheader("Wallet balance and ledger entries")
    wallets = st.session_state["wallets"]
    if not wallets:
        st.info("Create a wallet first.")
    else:
        wallet_ids = [wallet["id"] for wallet in wallets]
        wallet_options = {
            f"{wallet['currency']} | {wallet['id']}": wallet["id"] for wallet in wallets
        }
        selected_wallet_label = st.selectbox(
            "Wallet",
            options=list(wallet_options),
            key="ledger_wallet",
        )
        selected_wallet_id = wallet_options[selected_wallet_label]
        if st.button("Refresh wallet and entries"):
            try:
                wallet_details = api_request(
                    base_url,
                    "GET",
                    f"/v1/wallets/{quote(selected_wallet_id, safe='')}",
                )
                entries = api_request(
                    base_url,
                    "GET",
                    f"/v1/wallets/{quote(selected_wallet_id, safe='')}/entries",
                    params={"limit": 100, "offset": 0},
                )
            except ApiError as exc:
                show_api_error(exc)
            else:
                remember("wallets", wallet_details)
                st.metric(
                    f"Balance ({wallet_details['currency']} minor units)",
                    wallet_details["balance_minor"],
                )
                st.dataframe(entries["entries"], width="stretch", hide_index=True)

    st.divider()
    st.subheader("Look up a transfer")
    with st.form("lookup_transfer"):
        lookup_id = st.text_input("Transfer ID")
        lookup_transfer = st.form_submit_button("Look up")
    if lookup_transfer:
        try:
            transfer_details = api_request(
                base_url,
                "GET",
                f"/v1/transfers/{quote(lookup_id.strip(), safe='')}",
            )
        except ApiError as exc:
            show_api_error(exc)
        else:
            st.json(transfer_details)

    st.divider()
    st.subheader("Run ledger reconciliation")
    admin_token = st.text_input("Admin token", type="password")
    if st.button("Reconcile ledger"):
        try:
            report = api_request(
                base_url,
                "GET",
                "/v1/admin/reconciliation",
                headers={"X-Admin-Token": admin_token},
            )
        except ApiError as exc:
            show_api_error(exc)
        else:
            if report["status"] == "PASS":
                st.success("Reconciliation passed.")
            else:
                st.error("Reconciliation found problems.")
            st.json(report)
