# Phase 3: Internet Search Integration

## Status: COMPLETED

## Context

The FX Spot Staleness Investigation AI previously relied on a static knowledge base in `intelligence/currency_research.py` with hardcoded dictionaries for pegged currencies, liquidity, capital controls, central bank intervention, and holiday risk. Any currency pair not in the static tables received default values ("Floating", "Fully convertible", etc.).

Phase 3 integrates internet search so the system dynamically researches:
- Pegged currencies
- Currency regimes
- Central bank actions
- Trading restrictions
- Market events

The static KB remains as fallback. Web search supplements it on a best-effort basis.

## Library: `ddgs` (DuckDuckGo Search)

- Free, no API key, no account setup
- Works in a standalone `python main.py` execution
- Falls back gracefully to `requests`-based HTML scraping if unavailable
- Lightweight, pure Python

## New File Created

### `intelligence/web_search.py`

Reusable search utility module. No currency-business logic. Contains:

- `SearchResult` dataclass (title, url, snippet, query_used)
- In-memory `_search_cache` dict (process lifetime; keyed by query string)
- `_try_duckduckgo()` — wraps `DDGS.text()` with try/except (import from `ddgs`)
- `_try_requests_fallback()` — uses `requests` + `html.parser` for DuckDuckGo HTML scrape
- `_search()` — tries ddgs first, falls back to requests, caches
- Public functions:
  - `search_currency_info(base, quote)` — targeted queries for regime, controls, holidays
  - `search_central_bank_actions(currency)` — recent central bank actions
  - `search_market_events(pair)` — recent market events
- All queries catch exceptions per-query; one failure doesn't block others

## Files Modified

### `intelligence/currency_research.py`
- Extended `CurrencyIntelligence` dataclass with new Optional fields:
  - `web_regime: Optional[str] = None`
  - `web_capital_controls: Optional[str] = None`
  - `web_cb_intervention: Optional[str] = None`
  - `web_holiday_risk: Optional[str] = None`
  - `web_events: List[str] = field(default_factory=list)`
  - `search_errors: List[str] = field(default_factory=list)`
- Added `_try_extract_info(ci, snippet)` — keyword-based extraction (deterministic, no LLM)
- Added `_augment_with_web_search(ci)` — orchestrates all web searches into the CI instance
- Modified `research_currency(base, quote, enable_web_search=True)` — accepts flag, calls augmentation

### `analysis/verdict_engine.py`
- Extended `_compute_support_score()` with conservative web corroboration scoring:
  - +1 if `web_regime` is populated (web search found regime info)
  - +1 if `web_cb_intervention` is populated (web found CB actions)
  - +1 if `web_events` is non-empty (web found market events)
- Web score caps at +3 extra points

### `main.py`
- Added `enable_web_search=True` parameter to `investigate()`
- Passed through to `research_currency()`
- Extended `build_markdown()` with a new "## Web Research" section showing all web results
- Shows "No web research results available" if searches returned nothing
- Shows search diagnostics if errors occurred
- Removed hardcoded "/ 10" from evidence score display

### `requirements.txt`
- Added `ddgs>=8.0.0`

## Error Handling

| Condition | Behavior |
|-----------|----------|
| `ddgs` not installed | Falls back to requests-based scraping. No crash. |
| Both backends fail | Returns empty results. Static KB used as-is. |
| Network unavailable | All searches return `[]`; error logged to `search_errors` |
| One query fails | Other queries still run; error recorded |
| Rate limited | Requests-based fallback with `time.sleep(1)` between queries |

## Caching
- In-memory `Dict[str, List[SearchResult]]` keyed by query string
- Process lifetime (one investigation per `python main.py` run)
- Avoids redundant searches when same currency is base and quote

## Verification Results

1. ✅ Run `python main.py` with default USD/INR — "Web Research" section appears with live results
2. ✅ Evidence Score increased from 5 to 8 (web corroboration added +3 points)
3. ✅ Verdict remains correct (NON-GENUINE — source deviation override still fires first)
4. ✅ No dependency warnings after switching from `duckduckgo_search` to `ddgs`
5. ✅ Graceful fallback when search unavailable (static KB used as-is)

## Dependencies Added

- `ddgs>=8.0.0` (automatically installs `lxml` for HTML parsing)
