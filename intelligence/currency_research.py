from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class CurrencyIntelligence:
    currency_pair: str
    base: str
    quote: str

    regime: str
    liquidity: str
    capital_controls: str
    central_bank_intervention: str
    holiday_risk: str

    notes: str


# -----------------------------
# Static Knowledge Base (expandable)
# -----------------------------

PEGGED_CURRENCIES = {
    "USD/HKD": "Pegged",
    "SAR/USD": "Pegged",
    "AED/USD": "Pegged",
    "QAR/USD": "Pegged",
    "KWD/USD": "Managed Peg",
}

HIGH_LIQUIDITY = {
    "USD", "EUR", "JPY", "GBP", "CHF", "CAD", "AUD", "NZD"
}

EMERGING_MARKETS = {
    "INR", "IDR", "VND", "THB", "MYR", "PHP", "ZAR", "BRL", "MXN", "TRY", "RUB"
}

CAPITAL_CONTROLLED = {
    "INR": "Partial controls",
    "CNY": "High controls",
    "RUB": "High controls",
    "TRY": "Moderate controls"
}

CENTRAL_BANK_HEAVY_INTERVENTION = {
    "JPY": "Frequent intervention (BoJ)",
    "CHF": "Occasional intervention (SNB)",
    "CNY": "Strong managed fixing"
}

HOLIDAY_HEAVY_MARKETS = {
    "INR": "Moderate holiday impact",
    "CNY": "High holiday impact (Golden Week, Lunar New Year)",
    "JPY": "Moderate holiday impact",
}


# -----------------------------
# Core Logic
# -----------------------------

def _classify_liquidity(base: str, quote: str) -> str:
    if base in HIGH_LIQUIDITY and quote in HIGH_LIQUIDITY:
        return "Major"
    if base in EMERGING_MARKETS or quote in EMERGING_MARKETS:
        return "Minor"
    return "Exotic"


def _detect_regime(pair: str, base: str, quote: str) -> str:
    if pair in PEGGED_CURRENCIES:
        return PEGGED_CURRENCIES[pair]

    if base in CAPITAL_CONTROLLED or quote in CAPITAL_CONTROLLED:
        return "Managed Float"

    return "Floating"


def _capital_controls(base: str, quote: str) -> str:
    base_ctrl = CAPITAL_CONTROLLED.get(base)
    quote_ctrl = CAPITAL_CONTROLLED.get(quote)

    if base_ctrl or quote_ctrl:
        return f"{base_ctrl or 'None'} / {quote_ctrl or 'None'}"

    return "Fully convertible"


def _central_bank_intervention(base: str, quote: str) -> str:
    base_cb = CENTRAL_BANK_HEAVY_INTERVENTION.get(base)
    quote_cb = CENTRAL_BANK_HEAVY_INTERVENTION.get(quote)

    if base_cb or quote_cb:
        return f"{base_cb or 'No major intervention'} / {quote_cb or 'No major intervention'}"

    return "Low / Market-driven"


def _holiday_risk(base: str, quote: str) -> str:
    base_h = HOLIDAY_HEAVY_MARKETS.get(base)
    quote_h = HOLIDAY_HEAVY_MARKETS.get(quote)

    if base_h or quote_h:
        return f"{base_h or 'Low'} / {quote_h or 'Low'}"

    return "Low holiday impact"


def _generate_notes(regime: str, liquidity: str) -> str:
    notes = []

    if regime in ["Pegged", "Managed Peg"]:
        notes.append("Pegged/managed regime may produce low volatility or repeated rates.")

    if liquidity == "Exotic":
        notes.append("Low liquidity may cause irregular or stale pricing patterns.")

    if liquidity == "Minor":
        notes.append("Minor pair; occasional data gaps or vendor staleness possible.")

    if not notes:
        notes.append("No special structural factors affecting staleness identified.")

    return " ".join(notes)


# -----------------------------
# Public API
# -----------------------------

def research_currency(base: str, quote: str) -> CurrencyIntelligence:
    """
    Deterministic currency intelligence generator for staleness investigation.
    """

    pair = f"{base}/{quote}"

    regime = _detect_regime(pair, base, quote)
    liquidity = _classify_liquidity(base, quote)
    capital_controls = _capital_controls(base, quote)
    central_bank_intervention = _central_bank_intervention(base, quote)
    holiday_risk = _holiday_risk(base, quote)

    notes = _generate_notes(regime, liquidity)

    return CurrencyIntelligence(
        currency_pair=pair,
        base=base,
        quote=quote,
        regime=regime,
        liquidity=liquidity,
        capital_controls=capital_controls,
        central_bank_intervention=central_bank_intervention,
        holiday_risk=holiday_risk,
        notes=notes
    )


# -----------------------------
# Optional debug run
# -----------------------------

# if __name__ == "__main__":
#     result = research_currency("USD", "INR")
#
#     print("\nCURRENCY INTELLIGENCE")
#     print("----------------------")
#     print(result)