import yfinance as yf
from pprint import pprint
from datetime import date
from dotenv import load_dotenv
import os
import requests
load_dotenv()
api_key = os.getenv("API_KEY")
user_input = input("Choose which stock you want to pick: ").upper()

url = (
        f"https://www.alphavantage.co/query"
        f"?function=EARNINGS"
        f"&symbol={user_input}"
        f"&apikey={api_key}"
)
data = requests.get(url).json()

eps_for_10_years = {
    item["fiscalDateEnding"][:4]: float(item["reportedEPS"])
    for item in data["annualEarnings"][:10]
}
stock = yf.Ticker(user_input)
info = stock.info
book_value = info["bookValue"]
current_price = info["currentPrice"]
