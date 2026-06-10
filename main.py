import yfinance as yf
from pprint import pprint
from datetime import date
from dotenv import load_dotenv
import os
import requests
import pandas as pd
import matplotlib
import time
import streamlit
import flask
load_dotenv()
api_key = os.getenv("API_KEY")
class Analyze:
    def analyze_stock(self, query):
        print(f"\n--- Processing: {query} ---")
        search_url = (
            f"https://www.alphavantage.co/query"
            f"?function=SYMBOL_SEARCH"
            f"&keywords={query}"
            f"&apikey={api_key}"
        )
        search_data = requests.get(search_url).json()
        if "Note" in search_data or "Information" in search_data:
            print("Alpha Vantage API limit reached. Please wait a minute and try again.")
            return
        if not search_data.get("bestMatches"):
            print(f"No stock found for '{query}'.")
            return
        matches = search_data["bestMatches"]
        best_match = matches[0]
        clean_query = query.upper().replace(" ", "")
        for m in matches[:5]:
            if m.get("1. symbol", "").upper().split(".")[0] == clean_query:
                best_match = m
                break
        indian_matches = [
            m for m in matches[:5] 
            if "India" in m.get("4. region", "") and clean_query == m.get("1. symbol", "").upper().split(".")[0]
        ]
        if indian_matches:
            best_match = next((m for m in indian_matches if m["1. symbol"].upper().endswith(".NSE")), 
                         next((m for m in indian_matches if m["1. symbol"].upper().endswith(".BSE")), indian_matches[0]))
        symbol = best_match["1. symbol"]
        earnings_url = (
            f"https://www.alphavantage.co/query"
            f"?function=EARNINGS"
            f"&symbol={symbol}"
            f"&apikey={api_key}"
        )
        data = requests.get(earnings_url).json()
        eps_dictionary = {}
        if "annualEarnings" in data:
            eps_dictionary = {
                item["fiscalDateEnding"][:4]: float(item["reportedEPS"])
                for item in data["annualEarnings"][:10]
            }
        yf_symbol = symbol.replace(".NSE", ".NS").replace(".BSE", ".BO")
        if ".NS" not in yf_symbol and ".BO" not in yf_symbol and best_match.get("4. region") == "India":
             yf_symbol = f"{yf_symbol}.NS"
        stock = yf.Ticker(yf_symbol)
        info = stock.info
        if not eps_dictionary:
            financials = stock.financials
            if not financials.empty:
                target_row = 'Basic EPS' if 'Basic EPS' in financials.index else 'Diluted EPS'
                if target_row in financials.index:
                    eps_row = financials.loc[target_row]
                    if hasattr(eps_row, "iloc") and len(eps_row.shape) > 1:
                        eps_row = eps_row.iloc[0]
                    for dt, val in eps_row.items():
                        try:
                            temp_numeric = pd.to_numeric(val, errors='coerce')
                            if isinstance(temp_numeric, pd.Series):
                                num_val = float(temp_numeric.iloc[0])
                            else:
                                num_val = float(temp_numeric)
                            if not pd.isna(num_val):
                                year_key = str(getattr(dt, 'year', str(dt)[:4]))
                                eps_dictionary[year_key] = round(num_val, 2)
                        except (ValueError, TypeError, IndexError):
                            continue
        currency = info.get("currency", "Unknown")
        book_value = info.get("bookValue") or info.get("priceToBook")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        if current_price is None:
            try:
                history = stock.history(period="1d")
                if not history.empty:
                    current_price = history['Close'].iloc[-1]
            except Exception:
                pass
        date_current = date.today().strftime("%Y-%m-%d")
        print(f"Targeting symbol: {symbol} (Yahoo: {yf_symbol})")
        print(f"eps_dictionary: {eps_dictionary}")
        print(f"date_current: {date_current}")
        print(f"book_value: {book_value}")
        print(f"current_price: {current_price} {currency}")
        print("-" * 30)
analyzer = Analyze()
analyzer.analyze_stock("RELIANCE")
time.sleep(12)
analyzer.analyze_stock("HDFC BANK")
time.sleep(12)
analyzer.analyze_stock("Apple")
user_query = input("\nEnter another Stock Name or Ticker (e.g., 'Apple'): ")
analyzer.analyze_stock(user_query)
