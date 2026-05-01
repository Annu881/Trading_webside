# 🤖 Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI trading bot for the Binance Futures Testnet (USDT-M). Places **Market**, **Limit**, and **Stop-Market** orders with full validation, structured logging, and clear output.

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST client (auth, signing, HTTP)
│   ├── orders.py            # Order placement logic + output formatting
│   ├── validators.py        # Input validation (all raises ValueError)
│   └── logging_config.py   # File + console logging setup
├── logs/
│   └── trading_bot.log      # Auto-created on first run
├── cli.py                   # CLI entry point (argparse)
├── .env.example             # Template for credentials
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub account works)
3. Click **"API Key"** in the top-right → generate and copy your key & secret
4. The testnet provides free test USDT — no real money involved

### 2. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading_bot

# Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:
```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> **Never commit `.env` to version control.** It's already in `.gitignore`.

---

## 🚀 How to Run

All commands follow the pattern:

```bash
python cli.py <command> [options]
```

### Place a Market Order

```bash
# BUY 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Place a Limit Order

```bash
# SELL 0.001 BTC at $100,000 (limit)
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# BUY 0.01 ETH at $3,000 (limit), IOC time-in-force
python cli.py place --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3000 --time-in-force IOC
```

### Place a Stop-Market Order *(Bonus)*

```bash
# Trigger a BUY if price rises to $98,000
python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 98000
```

### Other Commands

```bash
# Check account balances
python cli.py account

# List all open orders
python cli.py open-orders

# List open orders for a specific symbol
python cli.py open-orders --symbol BTCUSDT

# Cancel a specific order
python cli.py cancel --symbol BTCUSDT --order-id 3789461

# Ping the testnet server
python cli.py ping
```

### Override Credentials via CLI

```bash
python cli.py place --api-key MY_KEY --api-secret MY_SECRET --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Control Log Verbosity

```bash
# Show DEBUG-level output on console (useful for development)
python cli.py --log-level DEBUG place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## 📋 Example Output

```
  ______              __  _               ____        __
 /_  __/______ _____/ / (_)___  ____ _  / __ )____  / /_
  / / / ___// // / _  / / / __ \/ __ `/ / __  / __ \/ __/
 / / / /  / _  / __ \/ / / / / /_/ / / /_/ / /_/ / /_
/_/ /_/   \___/\___/_/_/_/_/ /_/\_, / /_____/\____/\__/
                                /___/  Binance Futures Testnet

┌─────────────────────────────────────────┐
│            ORDER REQUEST SUMMARY         │
├─────────────────────────────────────────┤
│  Symbol        : BTCUSDT                │
│  Side          : BUY                    │
│  Order Type    : MARKET                 │
│  Quantity      : 0.001                  │
│  Price         : N/A                    │
│  Stop Price    : N/A                    │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│           ORDER RESPONSE DETAILS         │
├─────────────────────────────────────────┤
│  Order ID      : 3789452                │
│  Symbol        : BTCUSDT                │
│  Side          : BUY                    │
│  Type          : MARKET                 │
│  Status        : FILLED                 │
│  Quantity      : 0.001                  │
│  Executed Qty  : 0.001                  │
│  Avg Price     : 96842.50000            │
└─────────────────────────────────────────┘

✅  Order placed successfully!
```

---

## 📝 Logging

Logs are written to `logs/trading_bot.log` automatically. Each run appends to the file (rotating at 5 MB, keeping 3 backups).

Log format:
```
2025-05-01T09:00:02 | INFO     | trading_bot.orders | Order placed successfully — orderId=3789452 status=FILLED executedQty=0.001 avgPrice=96842.50000
```

What gets logged:
- Every order request (symbol, side, type, quantity, price)
- Full API response (orderId, status, executedQty, avgPrice)
- All validation errors
- All API errors (with error code and message)
- All unexpected exceptions (with stack trace at DEBUG level)

---

## 🧪 Validation Rules

| Field | Rule |
|-------|------|
| `symbol` | Non-empty, no spaces (e.g. `BTCUSDT`) |
| `side` | Must be `BUY` or `SELL` |
| `type` | Must be `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `quantity` | Positive decimal number |
| `price` | Required for `LIMIT`; forbidden for `MARKET` |
| `stop-price` | Required for `STOP_MARKET`; ignored otherwise |

---

## 🏗️ Architecture

| Layer | File | Responsibility |
|-------|------|---------------|
| CLI | `cli.py` | Argument parsing, sub-commands, user output |
| Order Logic | `bot/orders.py` | Validates → dispatches → formats response |
| API Client | `bot/client.py` | HMAC signing, HTTP requests, error handling |
| Validators | `bot/validators.py` | Pure validation functions, raise `ValueError` |
| Logging | `bot/logging_config.py` | File + console handler setup |

---

## 📦 Dependencies

```
requests>=2.31.0       # HTTP client
python-dotenv>=1.0.0   # .env file loading
```

No Binance SDK dependency — uses direct REST calls for full transparency and control.

---

## ⚠️ Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. For mainnet, pass a different `base_url` to `BinanceClient`.
2. **Hedge mode is OFF** — orders use the default one-way position mode.
3. **Quantity precision** — the bot passes quantities as-is. If Binance returns a filter error (`-1111`), adjust your quantity to match the symbol's `LOT_SIZE` step size.
4. **USDT-M futures only** — COIN-M futures use a different base URL and are not tested.

---

## 📜 License

MIT — free to use and modify.
