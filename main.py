import yfinance as yf
from pprint import pprint
from datetime import date
from dotenv import load_dotenv
import os
import requests
load_dotenv()
api_key = os.getenv("API_KEY")
url = (
    f"https://finnhub.io/api/v1/stock/financials-reported"
    f"?symbol=AAPL&freq=annual&token={api_key}"
)
data = requests.get(url).json()
pprint(data)
stock = yf.Ticker("TCS.NS")
info = stock.info
book_value = info['bookValue']
current_price = info['currentPrice']
today = date.today()