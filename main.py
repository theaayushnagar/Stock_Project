import yfinance as yf
from datetime import date
from dotenv import load_dotenv
import os
import requests
import pandas as pd
import matplotlib
import streamlit
import flask
import time
import pprint
load_dotenv()
api_key = os.getenv("API_KEY")
class Analyze:
    def analyze_stock(self, query):
        eps_dictionary = {}
        search_url = (
            f"https://api.twelvedata.com/symbol_search"
            f"?symbol={query}"
            f"&apikey={api_key}"
        )
        try:
            search_response = requests.get(search_url)
            search_data = search_response.json()
        except Exception:
            return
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
        earnings_url = (
            f"https://api.twelvedata.com/earnings"
            f"?symbol={td_symbol}"
            f"&apikey={api_key}"
        )
        try:
            earnings_response = requests.get(earnings_url)
            data = earnings_response.json()
        except Exception:
            data = {}
        if "earnings" in data:
            temp_yearly = {}
            seen_months = set()
            for item in data["earnings"]:
                report_date = item["date"]
                eps_val = item.get("eps_actual")
                year = report_date[:4]
                year_month = report_date[:7]
                if eps_val is not None:
                    if year_month not in seen_months:
                        temp_yearly.setdefault(year, []).append(float(eps_val))
                        seen_months.add(year_month)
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
            info = stock.info
        except Exception:
            info = {}
        if info.get("trailingEps"):
            current_year_str = str(date.today().year)
            eps_dictionary[current_year_str] = float(round(info.get("trailingEps"), 2))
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
        if len(eps_dictionary) < 4:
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
        if total_debt is None:
            try:
                bs = stock.balance_sheet
                total_debt = float(bs.loc['Total Debt'].iloc[0]) if 'Total Debt' in bs.index else None
            except Exception:
                pass
        net_income = info.get("netIncomeToCommon") or info.get("netIncome")
        if net_income is None:
            try:
                is_stmt = stock.financials
                net_income = float(is_stmt.loc['Net Income'].iloc[0]) if 'Net Income' in is_stmt.index else None
            except Exception:
                pass
        free_cash_flow = info.get("freeCashflow")
        if free_cash_flow is None:
            try:
                cf = stock.cashflow
                if not cf.empty:
                    if 'Free Cash Flow' in cf.index:
                        free_cash_flow = float(cf.loc['Free Cash Flow'].iloc[0])
                    else:
                        ocf_labels = ['Operating Cash Flow', 'Cash Flow From Operating Activities']
                        capex_labels = ['Capital Expenditure', 'Capital Expenditures', 'Investments In Property Plant And Equipment']
                        ocf = next((float(cf.loc[label].iloc[0]) for label in ocf_labels if label in cf.index), 0)
                        capex = next((float(cf.loc[label].iloc[0]) for label in capex_labels if label in cf.index), 0)
                        if ocf != 0:
                            free_cash_flow = float(ocf + capex)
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
        industry_name = info.get("industry")
        div_yield = info.get("dividendYield")
        price = current_price
        debt = total_debt
        net_inc = net_income
        free_c_f = free_cash_flow
        eps = eps_dictionary
        bv = book_value
        ind = industry_name
        div = div_yield
        return symbol, yf_symbol, currency, exchange, eps, date_current, price, bv, debt, net_inc, free_c_f, ind, div
analyzer = Analyze()
result = analyzer.analyze_stock("RELIANCE")
if result:
    sym, tk, curr, exch, eps_h, dt, prc, bv, dbt, inc, fcf, ind, div = result
    pe_ratio = prc / list(eps_h.values())[0] if eps_h and prc else "N/A"
    print(f"RELIANCE P/E Ratio: {pe_ratio}")
    print(f"Industry: {ind} | Dividend Yield: {div}")
