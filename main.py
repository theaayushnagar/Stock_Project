import yfinance as yf
from pprint import pprint
from datetime import date
from dotenv import load_dotenv
import os
import requests
import pandas as pd
load_dotenv()
api_key = os.getenv("API_KEY")
def analyze_stock(query):
    print(f"\n--- Processing: {query} ---")
    search_url = (
            f"https://www.alphavantage.co/query"
            f"?function=SYMBOL_SEARCH"
            f"&keywords={query}"
            f"&apikey={api_key}"
    )
    search_data = requests.get(search_url).json()
    if "Note" in search_data:
        print("Alpha Vantage API limit reached. Please wait a minute and try again.")
        return
    if not search_data.get("bestMatches"):
        print(f"No stock found for '{query}'.")
        return
    matches = search_data["bestMatches"]
    best_match = matches[0]
    for match in matches[:3]:
        m_symbol = match.get("1. symbol", "").upper()
        if "India" in match.get("4. region", "") and query.upper() in m_symbol:
            best_match = match
            break
    symbol = best_match["1. symbol"]
    earnings_url = (
            f"https://www.alphavantage.co/query"
            f"?function=EARNINGS"
            f"&symbol={symbol}"
            f"&apikey={api_key}"
    )
    data = requests.get(earnings_url).json()
    eps_dictionary_10years = {}
    if "annualEarnings" in data:
        eps_dictionary_10years = {
            item["fiscalDateEnding"][:4]: float(item["reportedEPS"])
            for item in data["annualEarnings"][:10]
        }
    yf_symbol = symbol.replace(".NSE", ".NS").replace(".BSE", ".BO")
    stock = yf.Ticker(yf_symbol)
    info = stock.info
    if not eps_dictionary_10years:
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
                            eps_dictionary_10years[year_key] = round(num_val, 2)
                    except (ValueError, TypeError, IndexError):
                        continue
    book_value = info.get("bookValue") 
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
    print(f"eps_dictionary_10years: {eps_dictionary_10years}")
    print(f"date_current: {date_current}")
    print(f"book_value: {book_value}")
    print(f"current_price: {current_price}")
    print("-" * 30)
analyze_stock("RELIANCE")
analyze_stock("HDFC BANK")
user_query = input("\nEnter another Stock Name or Ticker (e.g., 'Apple'): ")
analyze_stock(user_query)
