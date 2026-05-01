import os
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from bot.client import BinanceClient, BinanceClientError
from bot.orders import place_order

load_dotenv()

app = Flask(__name__)

# Basic in-memory client
def get_client(dry_run=False):
    api_key = os.environ.get("BINANCE_API_KEY", "")
    api_secret = os.environ.get("BINANCE_API_SECRET", "")
    if not dry_run and (not api_key or not api_secret):
        raise ValueError("Missing API credentials in .env file.")
    return BinanceClient(api_key=api_key or "dry", api_secret=api_secret or "run")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/place_order", methods=["POST"])
def api_place_order():
    data = request.json
    try:
        dry_run = data.get("dry_run", False)
        client = get_client(dry_run)
        
        # Determine time-in-force, defaults to GTC
        time_in_force = data.get("time_in_force", "GTC")
        
        response = place_order(
            client=client,
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("order_type", ""),
            quantity=data.get("quantity", ""),
            price=data.get("price") if data.get("price") else None,
            stop_price=data.get("stop_price") if data.get("stop_price") else None,
            time_in_force=time_in_force,
            reduce_only=data.get("reduce_only", False),
            dry_run=dry_run
        )
        
        return jsonify({
            "status": "success",
            "message": "Order placed successfully!",
            "data": response,
            "dry_run": dry_run
        })
        
    except ValueError as e:
        return jsonify({"status": "error", "message": f"Validation Error: {str(e)}"}), 400
    except BinanceClientError as e:
        return jsonify({"status": "error", "message": f"Binance API Error {e.code}: {e.message}"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": f"Unexpected Error: {str(e)}"}), 500

if __name__ == "__main__":
    print("🚀 Starting FastAPI Trading Bot Server at http://localhost:5000")
    app.run(debug=True, port=5000)
