"""
Binance Futures Testnet REST client.
Handles authentication (HMAC-SHA256 signatures) and raw HTTP calls.
"""

from __future__ import annotations

import hashlib
import hmac
import time
import urllib.parse
from typing import Any, Optional

import requests

from .logging_config import get_logger

logger = get_logger("client")

TESTNET_BASE_URL = "https://demo-fapi.binance.com"  # Binance Demo Trading API (demo.binance.com keys)
# Legacy testnet: "https://testnet.binancefuture.com"
_DEFAULT_TIMEOUT = 10  # seconds


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Responsibilities:
    - Sign requests with HMAC-SHA256.
    - Attach the API key header.
    - Perform GET / POST requests.
    - Raise BinanceClientError on API-level errors.
    - Log every request and response.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = _DEFAULT_TIMEOUT,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceClient initialised — base_url=%s", self._base_url)

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, query_string: str) -> str:
        return hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _build_signed_params(self, params: dict) -> dict:
        params["timestamp"] = self._timestamp()
        query_string = urllib.parse.urlencode(params)
        params["signature"] = self._sign(query_string)
        return params

    def _handle_response(self, response: requests.Response) -> Any:
        logger.debug(
            "HTTP %s %s — status=%d body=%s",
            response.request.method,
            response.url,
            response.status_code,
            response.text[:500],
        )
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceClientError(data["code"], data.get("msg", "Unknown error"))

        response.raise_for_status()
        return data

    # ── Public API methods ────────────────────────────────────────────────────

    def get_server_time(self) -> dict:
        """Ping the server and return its timestamp (no auth required)."""
        url = f"{self._base_url}/fapi/v1/time"
        logger.debug("GET %s", url)
        resp = self._session.get(url, timeout=self._timeout)
        return self._handle_response(resp)

    def get_exchange_info(self) -> dict:
        """Fetch exchange info (trading rules, symbols). No auth required."""
        url = f"{self._base_url}/fapi/v1/exchangeInfo"
        logger.debug("GET %s", url)
        resp = self._session.get(url, timeout=self._timeout)
        return self._handle_response(resp)

    def get_account(self) -> dict:
        """Fetch account information (balances, positions). Signed."""
        url = f"{self._base_url}/fapi/v2/account"
        params = self._build_signed_params({})
        logger.debug("GET %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        resp = self._session.get(url, params=params, timeout=self._timeout)
        return self._handle_response(resp)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> dict:
        """
        Place a new futures order.

        Args:
            symbol: Trading pair (e.g. BTCUSDT).
            side: BUY or SELL.
            order_type: MARKET, LIMIT, or STOP_MARKET.
            quantity: Order quantity.
            price: Limit price (LIMIT orders only).
            stop_price: Stop trigger price (STOP_MARKET orders).
            time_in_force: GTC / IOC / FOK (ignored for MARKET).
            reduce_only: True to mark as reduce-only.

        Returns:
            Raw API response dict.
        """
        url = f"{self._base_url}/fapi/v1/order"
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        if order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price
        if reduce_only:
            params["reduceOnly"] = "true"

        signed = self._build_signed_params(params)

        log_params = {k: v for k, v in signed.items() if k not in ("signature", "timestamp")}
        logger.info("Placing order — %s", log_params)

        resp = self._session.post(url, data=signed, timeout=self._timeout)
        result = self._handle_response(resp)
        logger.info("Order response — orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a specific order by ID."""
        url = f"{self._base_url}/fapi/v1/order"
        params = self._build_signed_params({"symbol": symbol, "orderId": order_id})
        logger.debug("GET order — symbol=%s orderId=%s", symbol, order_id)
        resp = self._session.get(url, params=params, timeout=self._timeout)
        return self._handle_response(resp)

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        url = f"{self._base_url}/fapi/v1/order"
        params = self._build_signed_params({"symbol": symbol, "orderId": order_id})
        logger.info("Cancelling order — symbol=%s orderId=%s", symbol, order_id)
        resp = self._session.delete(url, params=params, timeout=self._timeout)
        return self._handle_response(resp)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """List all open orders, optionally filtered by symbol."""
        url = f"{self._base_url}/fapi/v1/openOrders"
        raw: dict[str, Any] = {}
        if symbol:
            raw["symbol"] = symbol
        params = self._build_signed_params(raw)
        logger.debug("GET open orders — symbol=%s", symbol)
        resp = self._session.get(url, params=params, timeout=self._timeout)
        return self._handle_response(resp)
