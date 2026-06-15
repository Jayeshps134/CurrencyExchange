import requests
import pandas as pd


def get_fx_history(base, quote, start_date, end_date):

    url = (
        f"https://api.frankfurter.app/"
        f"{start_date}..{end_date}"
        f"?from={base}&to={quote}"
    )

    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        # API unreachable or non-200 — return empty DataFrame
        return pd.DataFrame(columns=["date", "rate"])

    if "rates" not in data:
        # Currency not supported by Frankfurter (e.g. OMR, SAR)
        return pd.DataFrame(columns=["date", "rate"])

    rows = []

    for date, rates in data["rates"].items():

        rows.append({
            "date": date,
            "rate": rates[quote]
        })

    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date")
