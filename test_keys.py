import requests
import time
import hmac
import hashlib
import urllib.parse
from dotenv import load_dotenv
import os

load_dotenv()
key = os.environ.get('BINANCE_API_KEY')
secret = os.environ.get('BINANCE_API_SECRET')

for base in ['https://testnet.binancefuture.com', 'https://demo-fapi.binance.com', 'https://fapi.binance.com']:
    ts = int(time.time() * 1000)
    params = {'timestamp': ts}
    qs = urllib.parse.urlencode(params)
    sig = hmac.new(secret.encode(), qs.encode(), hashlib.sha256).hexdigest()
    
    url = f"{base}/fapi/v2/account"
    # Send as params
    r = requests.get(url, params={**params, 'signature': sig}, headers={'X-MBX-APIKEY': key})
    print(f"[{base}] -> {r.status_code}")
    if r.status_code == 200:
        print("SUCCESS on", base)
        break
    else:
        print(r.text)
