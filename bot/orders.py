"""
Order placement logic — sits between the CLI and the raw BinanceClient.
Formats, dispatches, and pretty-prints order results.
"""

from __future__ import annotations

import random
import string
import time
from typing import Optional

from .client import BinanceClient, BinanceClientError
from .logging_config import get_logger
from .validators import validate_all

logger = get_logger("orders")


# ── Helper formatting ─────────────────────────────────────────────────────────

def _fmt_order_response(resp: dict) -> str:
    """Return a human-readable summary of an order response."""
    lines = [
        "",
        "┌─────────────────────────────────────────┐",
        "│           ORDER RESPONSE DETAILS         │",
        "├─────────────────────────────────────────┤",
        f"│  Order ID      : {str(resp.get('orderId', 'N/A')):<23} │",
        f"│  Client Ord ID : {str(resp.get('clientOrderId', 'N/A')):<23} │",
        f"│  Symbol        : {str(resp.get('symbol', 'N/A')):<23} │",
        f"│  Side          : {str(resp.get('side', 'N/A')):<23} │",
        f"│  Type          : {str(resp.get('type', 'N/A')):<23} │",
        f"│  Status        : {str(resp.get('status', 'N/A')):<23} │",
        f"│  Quantity      : {str(resp.get('origQty', 'N/A')):<23} │",
        f"│  Executed Qty  : {str(resp.get('executedQty', 'N/A')):<23} │",
        f"│  Avg Price     : {str(resp.get('avgPrice', 'N/A')):<23} │",
        f"│  Price         : {str(resp.get('price', 'N/A')):<23} │",
        f"│  Time In Force : {str(resp.get('timeInForce', 'N/A')):<23} │",
        "└─────────────────────────────────────────┘",
        "",
    ]
    return "\n".join(lines)


def _fmt_request_summary(params: dict) -> str:
    """Return a human-readable summary of what is about to be sent."""
    lines = [
        "",
        "┌─────────────────────────────────────────┐",
        "│            ORDER REQUEST SUMMARY         │",
        "├─────────────────────────────────────────┤",
        f"│  Symbol        : {str(params.get('symbol', '')):<23} │",
        f"│  Side          : {str(params.get('side', '')):<23} │",
        f"│  Order Type    : {str(params.get('order_type', '')):<23} │",
        f"│  Quantity      : {str(params.get('quantity', '')):<23} │",
        f"│  Price         : {str(params.get('price') or 'N/A'):<23} │",
        f"│  Stop Price    : {str(params.get('stop_price') or 'N/A'):<23} │",
        "└─────────────────────────────────────────┘",
        "",
    ]
    return "\n".join(lines)


# ── Mock response ────────────────────────────────────────────────────────────

def _make_mock_response(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str],
    stop_price: Optional[str],
    time_in_force: str,
) -> dict:
    """Return a realistic fake order response for dry-run mode."""
    order_id = random.randint(1_000_000, 9_999_999)
    client_order_id = "dryrun_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    mock_price = price or ("97500.00" if "BTC" in symbol else "1.00")
    status = "FILLED" if order_type == "MARKET" else "NEW"
    return {
        "orderId": order_id,
        "clientOrderId": client_order_id,
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "status": status,
        "origQty": quantity,
        "executedQty": quantity if status == "FILLED" else "0",
        "avgPrice": mock_price if status == "FILLED" else "0",
        "price": price or "0",
        "stopPrice": stop_price or "0",
        "timeInForce": time_in_force,
        "updateTime": int(time.time() * 1000),
    }


# ── Core order function ───────────────────────────────────────────────────────

def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
    time_in_force: str = "GTC",
    reduce_only: bool = False,
    dry_run: bool = False,
) -> dict:
    """
    Validate inputs, log the request, place the order, and print results.

    Args:
        client: Authenticated BinanceClient instance.
        symbol: Trading pair (e.g. BTCUSDT).
        side: BUY or SELL.
        order_type: MARKET, LIMIT, or STOP_MARKET.
        quantity: Order quantity.
        price: Limit price (LIMIT orders only).
        stop_price: Stop trigger price (STOP_MARKET only).
        time_in_force: GTC / IOC / FOK.
        reduce_only: Whether this is a reduce-only order.
        dry_run: If True, simulate the order without hitting the exchange.

    Returns:
        Raw order response dict from the exchange.

    Raises:
        ValueError: On invalid input.
        BinanceClientError: On API-level errors.
        requests.RequestException: On network failures.
    """
    # 1. Validate
    params = validate_all(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    # 2. Print + log request summary
    summary = _fmt_request_summary(params)
    print(summary)
    if dry_run:
        print("🔶  DRY-RUN mode — no real order will be sent.\n")
    logger.info(
        "Order request — symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s dry_run=%s",
        params["symbol"],
        params["side"],
        params["order_type"],
        params["quantity"],
        params["price"],
        params["stop_price"],
        dry_run,
    )

    # 3. Place (or mock)
    if dry_run:
        response = _make_mock_response(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
            time_in_force=time_in_force,
        )
        logger.info("[DRY-RUN] Mock order response — %s", response)
    else:
        try:
            response = client.place_order(
                symbol=params["symbol"],
                side=params["side"],
                order_type=params["order_type"],
                quantity=params["quantity"],
                price=params["price"],
                stop_price=params["stop_price"],
                time_in_force=time_in_force,
                reduce_only=reduce_only,
            )
        except BinanceClientError as exc:
            logger.error("API error placing order: %s", exc)
            print(f"\n❌  Order FAILED — API error {exc.code}: {exc.message}\n")
            raise
        except Exception as exc:
            logger.error("Unexpected error placing order: %s", exc, exc_info=True)
            print(f"\n❌  Order FAILED — {exc}\n")
            raise

    # 4. Print + log response
    detail = _fmt_order_response(response)
    print(detail)
    logger.info(
        "Order placed successfully — orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    print("✅  Order placed successfully!\n")
    return response
