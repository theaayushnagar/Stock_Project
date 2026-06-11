import yfinance as yf
from datetime import date
from dotenv import load_dotenv
import os
import requests
import pandas as pd
import matplotlib
import streamlit
import flask
load_dotenv()
api_key = os.getenv("API_KEY")
class Analyze:
    def analyze_stock(self, query):
        print(f"\n--- Processing: {query} ---")
        search_url = (
            f"https://api.twelvedata.com/symbol_search"
            f"?symbol={query}"
            f"&apikey={api_key}"
        )
        search_data = requests.get(search_url).json()
        if search_data.get("status") == "error":
            return
        matches = search_data.get("data", [])
        if not matches:
            return
        best_match = matches[0]
        indian_matches = [m for m in matches if m.get("country") == "India"]
        if indian_matches:
            best_match = next((m for m in indian_matches if m.get("exchange") == "NSE"), 
                         next((m for m in indian_matches if m.get("exchange") == "BSE"), indian_matches[0]))
        else:
            best_match = next((m for m in matches if m.get("exchange") in ["NASDAQ", "NYSE"]), matches[0])
        symbol = best_match["symbol"]
        exchange = best_match.get("exchange", "")
        td_symbol = f"{symbol}:{exchange}" if exchange else symbol
        current_year = date.today().year
        earnings_url = (
            f"https://api.twelvedata.com/earnings"
            f"?symbol={td_symbol}"
            f"&apikey={api_key}"
        )
        data = requests.get(earnings_url).json()
        eps_dictionary = {}
        if "earnings" in data:
            temp_yearly = {}
            seen_dates = set()
            for item in data["earnings"]:
                report_date = item["date"]
                year = report_date[:4]
                if item.get("eps_actual") is not None and int(year) <= current_year:
                    if report_date not in seen_dates:
                        temp_yearly.setdefault(year, []).append(float(item["eps_actual"]))
                        seen_dates.add(report_date)
            for year, vals in temp_yearly.items():
                eps_dictionary[year] = round(sum(vals), 2)

        yf_symbol = symbol
        if exchange == "NSE":
            yf_symbol = f"{symbol}.NS"
        elif exchange == "BSE":
            yf_symbol = f"{symbol}.BO"
        elif best_match.get("country") == "India" and ".NS" not in yf_symbol:
            yf_symbol = f"{symbol}.NS"
        stock = yf.Ticker(yf_symbol)
        try:
            splits = stock.splits.sort_index(ascending=False)
            if not splits.empty:
                for split_date, ratio in splits.items():
                    split_year = split_date.year
                    for year in eps_dictionary.keys():
                        if int(year) < split_year:
                            eps_dictionary[year] = round(eps_dictionary[year] / ratio, 2)
        except Exception:
            pass
        try:
            info = stock.info
        except Exception:
            info = {}
        if len(eps_dictionary) < 2:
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
                                if year_key not in eps_dictionary:
                                    eps_dictionary[year_key] = float(round(num_val, 2))
                        except (ValueError, TypeError, IndexError):
                            continue
        eps_dictionary = dict(sorted(eps_dictionary.items(), reverse=True))
        currency = info.get("currency", "Unknown")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        if current_price is None:
            try:
                current_price = getattr(stock.fast_info, 'last_price', None)
            except:
                pass
        total_debt = info.get("totalDebt")
        net_income = info.get("netIncomeToCommon")
        free_cash_flow = info.get("freeCashflow")
        if free_cash_flow is None:
            try:
                cf = stock.cashflow
                if not cf.empty:
                    if 'Free Cash Flow' in cf.index:
                        free_cash_flow = float(cf.loc['Free Cash Flow'].iloc[0])
                    elif 'Operating Cash Flow' in cf.index and 'Capital Expenditure' in cf.index:
                        free_cash_flow = float(cf.loc['Operating Cash Flow'].iloc[0] + cf.loc['Capital Expenditure'].iloc[0])
            except Exception:
                pass
        if current_price is None:
            try:
                history = stock.history(period="1d")
                if not history.empty:
                    current_price = float(history['Close'].iloc[-1])
            except Exception:
                pass
        book_value = info.get("bookValue")
        if not book_value and info.get("priceToBook") and current_price:
            book_value = current_price / info.get("priceToBook")
        date_current = date.today().strftime("%Y-%m-%d")
        print(f"Targeting symbol: {yf_symbol} (Native: {symbol})")
        print(f"Currency: {currency} | Exchange: {exchange}")
        print(f"EPS Type: Annualized Fiscal (Adjusted for Splits)")
        print(f"EPS History: {dict(list(eps_dictionary.items())[:5])}") # Show top 5 years
        print(f"Analysis Date: {date_current}")
        print(f"Price: {current_price} | Book Value: {round(book_value, 2) if book_value else 'N/A'}")
        print(f"Debt: {total_debt if total_debt else 'N/A'}")
        print(f"Net Income: {net_income if net_income else 'N/A'}")
        print(f"Free Cash Flow: {free_cash_flow if free_cash_flow else 'N/A'}")
        print("-" * 30)
analyzer = Analyze()
analyzer.analyze_stock("RELIANCE")
analyzer.analyze_stock("HDFC BANK")
analyzer.analyze_stock("Apple")
user_query = input("\nEnter another Stock Name or Ticker (e.g., 'Apple'): ")
analyzer.analyze_stock(user_query)
