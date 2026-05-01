#!/usr/bin/env python3
"""
cli.py — Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
    # Market BUY
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

    # Stop-Market BUY
    python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

    # Query account balance
    python cli.py account

    # List open orders
    python cli.py open-orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logging
from bot.orders import place_order

# ── Env / credentials ─────────────────────────────────────────────────────────
load_dotenv()

BANNER = r"""
  ______              __  _               ____        __
 /_  __/______ _____/ / (_)___  ____ _  / __ )____  / /_
  / / / ___/ // / _  / / / __ \/ __ `/ / __  / __ \/ __/
 / / / /  / _  / __ \/ / / / / /_/ / / /_/ / /_/ / /_
/_/ /_/   \___/\___/_/_/_/_/ /_/\_, / /_____/\____/\__/
                                /___/  Binance Futures Testnet
"""


def _get_client(args: argparse.Namespace) -> BinanceClient:
    """Build a BinanceClient from env vars or CLI flags."""
    # In dry-run mode, credentials are not needed
    api_key = getattr(args, "api_key", None) or os.environ.get("BINANCE_API_KEY", "")
    api_secret = getattr(args, "api_secret", None) or os.environ.get("BINANCE_API_SECRET", "")

    if not getattr(args, "dry_run", False) and (not api_key or not api_secret):
        print(
            "\n❌  API credentials not found.\n"
            "    Set BINANCE_API_KEY and BINANCE_API_SECRET in a .env file\n"
            "    or pass --api-key / --api-secret flags.\n"
            "    Tip: use --dry-run to simulate without keys.\n"
        )
        sys.exit(1)

    return BinanceClient(api_key=api_key or "dry", api_secret=api_secret or "run")


# ── Sub-command handlers ──────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace) -> None:
    """Handle the 'place' sub-command."""
    client = _get_client(args)
    try:
        place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
            reduce_only=args.reduce_only,
            dry_run=args.dry_run,
        )
    except (ValueError, BinanceClientError) as exc:
        # already logged & printed inside place_order
        sys.exit(1)
    except Exception as exc:
        print(f"\n❌  Unexpected error: {exc}\n")
        sys.exit(1)


def cmd_account(args: argparse.Namespace) -> None:
    """Handle the 'account' sub-command — display wallet balances."""
    client = _get_client(args)
    try:
        info = client.get_account()
    except BinanceClientError as exc:
        print(f"\n❌  API error {exc.code}: {exc.message}\n")
        sys.exit(1)

    print("\n📊  Account balances (non-zero assets):\n")
    for asset in info.get("assets", []):
        wb = float(asset.get("walletBalance", 0))
        if wb != 0:
            print(
                f"  {asset['asset']:<10}  wallet={wb:.4f}  "
                f"unrealised PnL={float(asset.get('unrealizedProfit', 0)):.4f}"
            )
    print()


def cmd_open_orders(args: argparse.Namespace) -> None:
    """Handle the 'open-orders' sub-command."""
    client = _get_client(args)
    try:
        orders = client.get_open_orders(symbol=args.symbol)
    except BinanceClientError as exc:
        print(f"\n❌  API error {exc.code}: {exc.message}\n")
        sys.exit(1)

    if not orders:
        print("\n  No open orders.\n")
        return

    print(f"\n📋  Open orders ({len(orders)}):\n")
    for o in orders:
        print(
            f"  [{o['orderId']}] {o['symbol']}  {o['side']}  {o['type']}  "
            f"qty={o['origQty']}  price={o['price']}  status={o['status']}"
        )
    print()


def cmd_cancel(args: argparse.Namespace) -> None:
    """Handle the 'cancel' sub-command."""
    client = _get_client(args)
    try:
        resp = client.cancel_order(symbol=args.symbol, order_id=args.order_id)
        print(f"\n✅  Order {resp.get('orderId')} cancelled — status={resp.get('status')}\n")
    except BinanceClientError as exc:
        print(f"\n❌  API error {exc.code}: {exc.message}\n")
        sys.exit(1)


def cmd_ping(args: argparse.Namespace) -> None:
    """Ping the testnet server and print server time."""
    client = _get_client(args)
    try:
        resp = client.get_server_time()
        print(f"\n🏓  Testnet server time: {resp.get('serverTime')} ms\n")
    except Exception as exc:
        print(f"\n❌  Ping failed: {exc}\n")
        sys.exit(1)


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Global flags
    parser.add_argument("--api-key", dest="api_key", help="Binance API key (overrides env)")
    parser.add_argument("--api-secret", dest="api_secret", help="Binance API secret (overrides env)")
    parser.add_argument(
        "--log-level",
        dest="log_level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO)",
    )
    parser.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        help="Simulate orders locally without sending to the exchange (no API keys needed)",
    )

    sub = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    # ── place ──────────────────────────────────────────────────────────────────
    p_place = sub.add_parser("place", help="Place a new futures order")
    p_place.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    p_place.add_argument(
        "--side", required=True, choices=["BUY", "SELL"], help="Order side"
    )
    p_place.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type",
    )
    p_place.add_argument("--quantity", required=True, type=str, help="Order quantity")
    p_place.add_argument("--price", default=None, type=str, help="Limit price (LIMIT orders)")
    p_place.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        type=str,
        help="Stop trigger price (STOP_MARKET orders)",
    )
    p_place.add_argument(
        "--time-in-force",
        dest="time_in_force",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    p_place.add_argument(
        "--reduce-only",
        dest="reduce_only",
        action="store_true",
        help="Mark order as reduce-only",
    )
    p_place.set_defaults(func=cmd_place)

    # ── account ────────────────────────────────────────────────────────────────
    p_account = sub.add_parser("account", help="Show account balances")
    p_account.set_defaults(func=cmd_account)

    # ── open-orders ────────────────────────────────────────────────────────────
    p_open = sub.add_parser("open-orders", help="List open orders")
    p_open.add_argument("--symbol", default=None, help="Filter by symbol (optional)")
    p_open.set_defaults(func=cmd_open_orders)

    # ── cancel ─────────────────────────────────────────────────────────────────
    p_cancel = sub.add_parser("cancel", help="Cancel an open order")
    p_cancel.add_argument("--symbol", required=True, help="Trading pair")
    p_cancel.add_argument("--order-id", dest="order_id", required=True, type=int, help="Order ID")
    p_cancel.set_defaults(func=cmd_cancel)

    # ── ping ───────────────────────────────────────────────────────────────────
    p_ping = sub.add_parser("ping", help="Ping the testnet server")
    p_ping.set_defaults(func=cmd_ping)

    return parser


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    print(BANNER)
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(log_level=args.log_level)

    args.func(args)


if __name__ == "__main__":
    main()
