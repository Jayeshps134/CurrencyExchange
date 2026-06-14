import yfinance as yf
import pandas as pd


def get_fx_history(base, quote, start_date, end_date):

    ticker = f"{base}{quote}=X"

    df = yf.download(
        ticker,
        start=start_date,
        end=end_date,
        progress=False
    )

    df.columns = df.columns.get_level_values(0)
    result = pd.DataFrame()
    result["date"] = df.index
    result["rate"] = df["Close"].values
    return result.reset_index(drop=True)