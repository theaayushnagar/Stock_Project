import yfinance as yf
from datetime import date
from dotenv import dotenv_values
from pathlib import Path
import os
import requests
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent


def get_api_key():
    environment_key = os.getenv("API_KEY")
    if environment_key and environment_key.strip():
        return environment_key.strip()
    file_key = dotenv_values(PROJECT_ROOT / ".env").get("API_KEY")
    return file_key.strip() if isinstance(file_key, str) and file_key.strip() else None


def safe_float(value, default=0):
    if value is None:
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if pd.isna(number):
        return default
    return number


def safe_divide(numerator, denominator, default=0):
    numerator = safe_float(numerator, None)
    denominator = safe_float(denominator, None)
    if numerator is None or denominator in (None, 0):
        return default
    return numerator / denominator


class Analyze:
    def analyze_stock(self, query):
        query = (query or "").strip()
        if not query:
            return "Please enter a stock symbol or company name."
        api_key = get_api_key()
        if not api_key:
            return "Missing API_KEY. Set it in the deployment environment or project .env file."
        eps_dictionary = {}
        search_url = "https://api.twelvedata.com/symbol_search"
        search_params = {"symbol": query, "apikey": api_key}
        try:
            search_response = requests.get(search_url, params=search_params, timeout=10)
            search_response.raise_for_status()
            search_data = search_response.json()
        except Exception:
            return "Could not connect to TwelveData symbol search. Check your network and try again."
        if search_data.get("status") == "error":
            return f"TwelveData error: {search_data.get('message', 'request rejected')}"
        matches = search_data.get("data", [])
        if not matches:
            return "No stock symbol found for that search. Check the ticker or company name."
        best_match = matches[0]
        indian_matches = [m for m in matches if m.get("country") == "India"]
        if indian_matches:
            best_match = next(
                (m for m in indian_matches if m.get("exchange") == "NSE"),
                next((m for m in indian_matches if m.get("exchange") == "BSE"), indian_matches[0])
            )
        else:
            best_match = next(
                (m for m in matches if m.get("exchange") in ["NASDAQ", "NYSE"]),
                matches[0]
            )
        symbol = best_match["symbol"]
        exchange = best_match.get("exchange", "")
        td_symbol = f"{symbol}:{exchange}" if exchange else symbol
        earnings_url = "https://api.twelvedata.com/earnings"
        earnings_params = {"symbol": td_symbol, "apikey": api_key}
        try:
            earnings_response = requests.get(earnings_url, params=earnings_params, timeout=10)
            earnings_response.raise_for_status()
            data = earnings_response.json()
        except Exception:
            data = {}
        if "earnings" in data:
            temp_yearly = {}
            seen_months = set()
            for item in data["earnings"]:
                report_date = item["date"]
                eps_val = item.get("eps_actual")
                eps_num = safe_float(eps_val, None)
                year = report_date[:4]
                year_month = report_date[:7]
                if eps_num is not None:
                    if year_month not in seen_months:
                        temp_yearly.setdefault(year, []).append(eps_num)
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
        trailing_eps = safe_float(info.get("trailingEps"), None)
        if trailing_eps is not None:
            current_year_str = str(date.today().year)
            eps_dictionary[current_year_str] = float(round(trailing_eps, 2))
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
            try:
                financials = stock.financials
            except Exception:
                financials = pd.DataFrame()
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
        eps_list = list(eps_dictionary.values())
        currency = info.get("currency", "Unknown")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        if current_price is None:
            try:
                current_price = getattr(stock.fast_info, 'last_price', None)
            except Exception:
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
        date_current = date.today().strftime("%Y-%m-%d")
        company_name = info.get("longName") or info.get("shortName") or best_match.get("name")
        industry_name = info.get("industry")
        sector_name = info.get("sector")
        quote_type = info.get("quoteType")
        dividend_yield = info.get("dividendYield")
        dividend_rate = info.get("dividendRate")
        market_cap = info.get("marketCap")
        debt_to_equity = info.get("debtToEquity")
        current_ratio = info.get("currentRatio")
        price = safe_float(current_price)
        debt = total_debt
        net_inc = net_income
        free_c_f = free_cash_flow
        eps = eps_list
        bv = safe_float(book_value)
        sales = info.get("totalRevenue")
        if dividend_yield and dividend_yield < 1:
            dividend_yield *= 100
        eps_gr = 0
        if len(eps) > 1 and eps[-1] > 0 and eps[0] > 0:
            eps_gr = ((eps[0] / eps[-1]) ** (1 / (len(eps) - 1)) - 1) * 100
        pe_ratio = 0
        if len(eps) > 0 and eps[0] != 0:
            pe_ratio = price / eps[0]
        intrinsic_pe = max(10, min(eps_gr, 30))
        intrinsic_value = 0
        if len(eps) > 0:
            intrinsic_value = intrinsic_pe * eps[0]
        peg_ratio = 0
        if eps_gr > 0:
            peg_ratio = pe_ratio / (eps_gr / 100)
        bv_ratio = 0
        if bv != 0:
            bv_ratio = price / bv
        roe = 0
        roe = safe_divide(net_inc, info.get("totalStockholdersEquity"))
        fcf_ratio = safe_divide(free_c_f, sales)
        div_P_ratio = safe_divide(dividend_rate, eps[0] if len(eps) > 0 else 0)
        net_margin = safe_divide(net_inc, sales)
        return (
            f"Symbol: {symbol}\n"
            f"Exchange: {exchange}\n"
            f"Company Name: {company_name}\n"
            f"Sector: {sector_name}\n"
            f"Industry: {industry_name}\n"
            f"Quote Type: {quote_type}\n"
            f"Date: {date_current}\n"
            f"Current Price: {price}\n"
            f"Market Cap: {market_cap}\n"
            f"EPS: {eps[0] if len(eps) > 0 else 0}\n"
            f"EPS Growth: {eps_gr}\n"
            f"PE Ratio: {pe_ratio}\n"
            f"PEG Ratio: {peg_ratio}\n"
            f"Book Value Ratio: {bv_ratio}\n"
            f"ROE: {roe}\n"
            f"FCF Ratio: {fcf_ratio}\n"
            f"Net Margin: {net_margin}\n"
            f"Debt: {debt}\n"
            f"Debt to Equity: {debt_to_equity}\n"
            f"Current Ratio: {current_ratio}\n"
            f"Revenue: {sales}\n"
            f"Net Income: {net_inc}\n"
            f"Dividend: {dividend_rate}\n"
            f"Dividend Yield: {dividend_yield}\n"
            f"Dividend Payout Ratio: {div_P_ratio}\n"
            f"Intrinsic PE: {intrinsic_pe}\n"
            f"Intrinsic Value: {intrinsic_value}"
        )
if __name__ == "__main__":
    a = Analyze()
    user_input = input("Please enter your stock: ")
    print(a.analyze_stock(user_input))