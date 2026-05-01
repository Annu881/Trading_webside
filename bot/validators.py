"""
Input validation for trading bot CLI arguments.
All validators raise ValueError with clear messages on invalid input.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """
    Ensure symbol is a non-empty uppercase string (e.g. BTCUSDT).

    Args:
        symbol: Trading pair symbol.

    Returns:
        Uppercased symbol.

    Raises:
        ValueError: If symbol is empty or contains spaces.
    """
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if " " in symbol:
        raise ValueError(f"Symbol '{symbol}' must not contain spaces.")
    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side.

    Args:
        side: 'BUY' or 'SELL' (case-insensitive).

    Returns:
        Uppercased side string.

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate order type.

    Args:
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET' (case-insensitive).

    Returns:
        Uppercased order type string.

    Raises:
        ValueError: If order type is not recognised.
    """
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> str:
    """
    Validate that quantity is a positive number.

    Args:
        quantity: Order quantity (string or float).

    Returns:
        Quantity as a string (preserves precision for the API).

    Raises:
        ValueError: If quantity is not a positive number.
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty}.")
    return str(qty)


def validate_price(price: Optional[str | float], order_type: str) -> Optional[str]:
    """
    Validate price field based on order type.

    Args:
        price: Price value (required for LIMIT / STOP_MARKET).
        order_type: The already-validated order type string.

    Returns:
        Price as a string, or None for MARKET orders.

    Raises:
        ValueError: If price is required but missing/invalid, or provided for MARKET.
    """
    if order_type == "MARKET":
        if price is not None:
            raise ValueError("Price should not be supplied for MARKET orders.")
        return None

    # Only LIMIT requires a price; STOP_MARKET uses stop_price instead
    if order_type == "STOP_MARKET":
        if price is not None:
            raise ValueError("Price should not be supplied for STOP_MARKET orders; use --stop-price instead.")
        return None

    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than zero, got {p}.")
    return str(p)


def validate_stop_price(
    stop_price: Optional[str | float], order_type: str
) -> Optional[str]:
    """
    Validate stop price (only relevant for STOP_MARKET orders).

    Args:
        stop_price: Stop trigger price.
        order_type: The already-validated order type string.

    Returns:
        Stop price as a string, or None.

    Raises:
        ValueError: If stop_price is required but missing/invalid.
    """
    if order_type != "STOP_MARKET":
        return None  # not used for other types

    if stop_price is None:
        raise ValueError("stopPrice is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"stopPrice '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"stopPrice must be greater than zero, got {sp}.")
    return str(sp)


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """
    Run all validators and return a clean params dict.

    Returns:
        Dict with keys: symbol, side, order_type, quantity, price, stop_price.

    Raises:
        ValueError: On any validation failure.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_order_type = validate_order_type(order_type)
    v_quantity = validate_quantity(quantity)
    v_price = validate_price(price, v_order_type)
    v_stop_price = validate_stop_price(stop_price, v_order_type)

    return {
        "symbol": v_symbol,
        "side": v_side,
        "order_type": v_order_type,
        "quantity": v_quantity,
        "price": v_price,
        "stop_price": v_stop_price,
    }
