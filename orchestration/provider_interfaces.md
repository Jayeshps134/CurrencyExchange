# Provider Interfaces

> **Purpose**: Document the adapter interface pattern for all pluggable components. Any framework (LangChain, CrewAI, AutoGen, custom Python, bash) can add a new provider by following these contracts.

---

## 1. Data Source Provider Interface

Each data source must expose a single function with the following signature.

### Function Signature

```python
def get_fx_history(
    base: str,
    quote: str,
    start_date: str,
    end_date: str
) -> pd.DataFrame
```

### Parameters

| Parameter | Type | Format | Description |
|-----------|------|--------|-------------|
| `base` | string | ISO 4217 (3-letter) | Base currency code, e.g. "USD" |
| `quote` | string | ISO 4217 (3-letter) | Quote currency code, e.g. "INR" |
| `start_date` | string | YYYY-MM-DD | Start of analysis window |
| `end_date` | string | YYYY-MM-DD | End of analysis window (typically COB date) |

### Return Value

```python
pd.DataFrame(columns=["date", "rate"])
```

| Column | Type | Description |
|--------|------|-------------|
| `date` | datetime or string | Trading date (parsed to datetime downstream) |
| `rate` | float | FX spot rate |

### Error Handling

On any failure (network error, unsupported currency, API error), return:

```python
pd.DataFrame(columns=["date", "rate"])
```

**Never raise exceptions.** Empty DataFrames are handled gracefully by all downstream consumers.

### Configuration

Each data source gets a configuration block in `orchestration/config_schema.json` under `data_sources`:

```json
{
  "my_source": {
    "enabled": true,
    "base_url": "https://api.example.com",
    "timeout_seconds": 30
  }
}
```

### Existing Implementations

| Source | Module | File |
|--------|--------|------|
| Frankfurter | `data_sources.frankfurter` | `data_sources/frankfurter.py` |
| Yahoo Finance | `data_sources.yahoo` | `data_sources/yahoo.py` |

### Adding a New Source

1. Create `data_sources/new_source.py` with a `get_fx_history()` function matching the signature above.
2. Add a configuration block in `orchestration/config_schema.json` under `data_sources`.
3. Add a node entry in `orchestration/workflow.json` in Phase 1 (Data Acquisition).
4. If it should run in parallel with existing fetches, add it to the `parallel_data_fetch` group.
5. Register it in the orchestrator's data source dispatcher.

---

## 2. LLM Provider Interface

LLM providers generate optional commentary on investigation results. They **never calculate metrics** and **never override the deterministic verdict**.

### Provider Dispatcher

The dispatcher in `analysis/llm_investigator.py` routes to provider-specific caller functions:

```python
PROVIDERS = {
    "claude": {
        "class": Anthropic,           # SDK class (used for type checking)
        "supports_vision": True,
        "env_key": "ANTHROPIC_API_KEY",
        "default_model": "claude-sonnet-4-20250514",
    },
    "deepseek": {
        "class": OpenAI,              # Uses OpenAI-compatible API
        "supports_vision": False,
        "env_key": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
        "base_url": "https://api.deepseek.com",
    },
}
```

### Provider Calling Convention

Providers are called via a dispatch function in `analysis/llm_investigator.py`:

#### Stale Commentary

```python
def llm_investigate(
    pair: str,
    cobdate: str,
    period_days: int,
    exception_type: str,
    reported_staleness_days: int | None,
    reported_longest_days: int | None,
    reported_current_days: int | None,
    reported_daily_move: float | None,
    reported_upper_tail: float | None,
    reported_lower_tail: float | None,
    frankfurter_metrics: dict,
    yahoo_metrics: dict,
    frankfurter_tail: dict,
    yahoo_tail: dict,
    comparison: dict | None,
    intelligence: dict,
    verdict: dict,
    enable_web_search: bool,
    llm_provider: str,
    chart_path: str | None,
    tail_chart_path: str | None,
) -> dict | None
```

#### Tail Commentary

```python
def tail_llm_investigate(
    pair: str,
    cobdate: str,
    period_days: int,
    exception_type: str,
    reported_daily_move: float | None,
    reported_upper_tail: float | None,
    reported_lower_tail: float | None,
    frankfurter_tail: dict,
    yahoo_tail: dict,
    tail_comparison: dict | None,
    intelligence: dict,
    verdict: dict,
    enable_web_search: bool,
    llm_provider: str,
    chart_path: str | None,
    tail_chart_path: str | None,
) -> dict | None
```

### Return Value

```python
{
    "verdict_context": "...",      # Freeform LLM commentary
    "source_assessment": "...",    # Assessment of source agreement
    "currency_context": "...",     # Currency regime context from LLM
    "final_assessment": "..."      # Overall interpretive assessment
}
```

Or `None` on any failure (graceful degradation).

### Adding a New LLM Provider

1. **If OpenAI-compatible**: Add a config dict to the `PROVIDERS` registry in `analysis/llm_investigator.py` with `env_key`, `default_model`, `base_url`, and `supports_vision`.
2. **If custom API**: Add a config entry AND implement a `_call_<provider>()` function in `analysis/llm_investigator.py` following the pattern of `_call_claude()` or `_call_openai_compat()`.
3. Add the provider enum value to `input_schema.json` (`llm_provider` field).
4. Add a configuration block in `orchestration/config_schema.json` under `llm_providers`.

### Vision Support

- Providers with `supports_vision: true` receive encoded chart images in the prompt.
- Providers without vision support receive only text prompts.
- This is handled by the dispatcher — individual provider callers do not need to worry about it.

---

## 3. Web Search Provider Interface

Web search providers augment currency intelligence with real-time information.

### Function Signature

```python
def search_currency_info(base: str, quote: str) -> list[SearchResult]

def search_central_bank_actions(currency: str) -> list[SearchResult]

def search_market_events(pair: str) -> list[SearchResult]
```

### SearchResult Dataclass

```python
@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    query_used: str
```

### Error Handling

Return an **empty list** on any failure. Never raise exceptions. In-memory caching is applied at the `web_search.py` level to avoid redundant queries.

### Adding a New Search Provider

1. Implement a function matching the `search(query: str) -> list[SearchResult]` signature.
2. Add it to the dispatch chain in `_search()` within `intelligence/web_search.py`:

```python
def _search(query: str) -> list[SearchResult]:
    results = _try_duckduckgo(query)
    if results:
        return results
    results = _try_requests_fallback(query)
    if results:
        return results
    # Add new provider here:
    # results = _try_my_provider(query)
    # if results:
    #     return results
    return []
```

3. Add provider configuration in `orchestration/config_schema.json` under `web_search` > `provider`.

### Existing Implementations

| Provider | Function | Library | File |
|----------|----------|---------|------|
| DuckDuckGo | `_try_duckduckgo()` | `ddgs` | `intelligence/web_search.py` |
| HTML Fallback | `_try_requests_fallback()` | `requests` + `html.parser` | `intelligence/web_search.py` |

---

## 4. Custom Node Interface

Any node in the workflow must conform to this interface:

### Input/Output Contract

```
(inputs: dict) -> dict
```

- The input dict keys match the `inputs[].name` field in the node's `workflow.json` entry.
- The output dict keys and types match the node's declared output schema.
- Each node receives only the inputs declared in its `workflow.json` entry — no extra context.

### Error Strategy

The error strategy is declared in the node's `workflow.json` entry, NOT in the function itself:

| Strategy | Behavior | When to Use |
|----------|----------|-------------|
| `fail` | Abort the entire investigation | Input validation, report generation |
| `fallback` | Return default/empty data; pipeline continues | Data fetching, core analysis, verdict |
| `skip` | Return null; downstream handles absence | Charting, LLM commentary, comparison |

Functions should be pure: same inputs → same outputs (except for web search and LLM calls, which are inherently non-deterministic).

---

## 5. Configuration Provider Interface

Configuration values are resolved in order:

1. **Default values** from `orchestration/config_schema.json` (`default` keyword in each property)
2. **Environment variables** for sensitive values (API keys are never in config files)
3. **Runtime overrides** from the investigation input object

### API Key Resolution

API keys are **always** loaded from environment variables, never from config files:

```python
api_key = os.getenv(config["env_key"])  # e.g., os.getenv("ANTHROPIC_API_KEY")
```

The `env_key` field in each provider's config block specifies which environment variable to read.

---

## Summary: Adding a New Provider Checklist

### Data Source
- [ ] Create `data_sources/<name>.py` with `get_fx_history()`
- [ ] Add config block to `orchestration/config_schema.json`
- [ ] Add node to `orchestration/workflow.json`
- [ ] Add to `parallel_data_fetch` group if independent
- [ ] Register in data source dispatcher

### LLM Provider
- [ ] Add entry to `PROVIDERS` dict in `analysis/llm_investigator.py`
- [ ] Implement `_call_<name>()` if not OpenAI-compatible
- [ ] Add provider enum to `orchestration/contracts/input_schema.json`
- [ ] Add config block to `orchestration/config_schema.json`

### Web Search Provider
- [ ] Implement `search()` function
- [ ] Add to dispatch chain in `intelligence/web_search.py`
- [ ] Add provider value to enum in `orchestration/config_schema.json`

### Custom Node
- [ ] Implement function matching `(inputs: dict) -> dict`
- [ ] Define input/output contracts in `orchestration/contracts/`
- [ ] Add node to `orchestration/workflow.json`
- [ ] Choose and declare error strategy
