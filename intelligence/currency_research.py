from dataclasses import dataclass, field
from typing import Dict, List, Optional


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

    # Phase 3 — web search results (populated by _augment_with_web_search)
    web_regime: Optional[str] = None
    web_capital_controls: Optional[str] = None
    web_cb_intervention: Optional[str] = None
    web_holiday_risk: Optional[str] = None
    web_events: List[str] = field(default_factory=list)
    search_errors: List[str] = field(default_factory=list)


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
# Web Search Augmentation (Phase 3)
# -----------------------------

def _try_extract_info(ci: CurrencyIntelligence, snippet: str) -> None:
    """
    Heuristically extract structured info from a web search snippet.

    Uses keyword matching (deterministic, no LLM).
    Only populates a field if it hasn't been populated yet (first match wins).
    """
    snippet_lower = snippet.lower()

    # Regime detection
    if ci.web_regime is None:
        if any(kw in snippet_lower for kw in ["pegged", "peg", "fixed rate", "currency board"]):
            ci.web_regime = snippet[:200]
        elif any(kw in snippet_lower for kw in ["managed float", "managed floating", "dirty float", "crawling peg"]):
            ci.web_regime = snippet[:200]

    # Capital controls
    if ci.web_capital_controls is None:
        if any(kw in snippet_lower for kw in [
            "capital control", "capital restriction", "non-deliverable",
            "convertibility", "onshore", "offshore", "ndf", "capital outflow",
            "foreign exchange control", "fx control",
        ]):
            ci.web_capital_controls = snippet[:200]

    # Central bank intervention
    if ci.web_cb_intervention is None:
        if any(kw in snippet_lower for kw in [
            "central bank", "intervention", "fixing", "rate defense",
            "forex reserve", "swap line", "monetary policy", "interest rate decision",
        ]):
            ci.web_cb_intervention = snippet[:200]

    # Holiday / market closure
    if ci.web_holiday_risk is None:
        if any(kw in snippet_lower for kw in [
            "holiday", "market closed", "trading halt", "lunar new year",
            "golden week", "diwali", "eid", "christmas", "new year",
            "bank holiday", "market closure",
        ]):
            ci.web_holiday_risk = snippet[:200]


def _augment_with_web_search(ci: CurrencyIntelligence) -> None:
    """
    Query web search for currency-specific information and populate
    the web_* fields on the CurrencyIntelligence instance.

    Best-effort: if all searches fail, the intelligence remains purely static.
    """
    try:
        from intelligence.web_search import (
            search_currency_info,
            search_central_bank_actions,
            search_market_events,
        )
    except ImportError:
        ci.search_errors.append("web_search module not available")
        return

    errors: List[str] = []

    # 1. General regime / capital controls / peg info
    try:
        results = search_currency_info(ci.base, ci.quote)
        for r in results:
            _try_extract_info(ci, r.snippet)
    except Exception as e:
        errors.append(f"Currency info search failed: {e}")

    # 2. Central bank actions for base currency
    try:
        cb_snippets = search_central_bank_actions(ci.base)
        if cb_snippets:
            ci.web_cb_intervention = " | ".join(cb_snippets[:2])
    except Exception as e:
        errors.append(f"CB search ({ci.base}) failed: {e}")

    # 3. Central bank actions for quote currency (skip if same as base)
    if ci.base != ci.quote:
        try:
            cb_snippets = search_central_bank_actions(ci.quote)
            if cb_snippets:
                quote_cb = " | ".join(cb_snippets[:2])
                if ci.web_cb_intervention:
                    ci.web_cb_intervention += f" / Quote: {quote_cb}"
                else:
                    ci.web_cb_intervention = f"Quote: {quote_cb}"
        except Exception as e:
            errors.append(f"CB search ({ci.quote}) failed: {e}")

    # 4. Market events
    try:
        events = search_market_events(f"{ci.base}/{ci.quote}")
        ci.web_events = events[:3]
    except Exception as e:
        errors.append(f"Market events search failed: {e}")

    ci.search_errors = errors


# -----------------------------
# Public API
# -----------------------------

def research_currency(base: str, quote: str, enable_web_search: bool = True) -> CurrencyIntelligence:
    """
    Deterministic currency intelligence generator for staleness investigation.

    Parameters
    ----------
    base, quote : str
        ISO currency codes.
    enable_web_search : bool
        If True, augment static KB with live web search results.

    Returns
    -------
    CurrencyIntelligence
    """
    pair = f"{base}/{quote}"

    regime = _detect_regime(pair, base, quote)
    liquidity = _classify_liquidity(base, quote)
    capital_controls = _capital_controls(base, quote)
    central_bank_intervention = _central_bank_intervention(base, quote)
    holiday_risk = _holiday_risk(base, quote)
    notes = _generate_notes(regime, liquidity)

    ci = CurrencyIntelligence(
        currency_pair=pair,
        base=base,
        quote=quote,
        regime=regime,
        liquidity=liquidity,
        capital_controls=capital_controls,
        central_bank_intervention=central_bank_intervention,
        holiday_risk=holiday_risk,
        notes=notes,
    )

    if enable_web_search:
        _augment_with_web_search(ci)

    return ci


# -----------------------------
# Optional debug run
# -----------------------------

# if __name__ == "__main__":
#     result = research_currency("USD", "INR")
#
#     print("\nCURRENCY INTELLIGENCE")
#     print("----------------------")
#     print(result)
