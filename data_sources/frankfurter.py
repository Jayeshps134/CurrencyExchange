import requests
import pandas as pd


def get_fx_history(base, quote, start_date, end_date):

    url = (
        f"https://api.frankfurter.app/"
        f"{start_date}..{end_date}"
        f"?from={base}&to={quote}"
    )

    response = requests.get(url)
    data = response.json()

    rows = []

    for date, rates in data["rates"].items():

        rows.append({
            "date": date,
            "rate": rates[quote]
        })

    df = pd.DataFrame(rows)

    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date")
