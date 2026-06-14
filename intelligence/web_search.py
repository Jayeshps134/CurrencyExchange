"""
Reusable web search utility for currency intelligence research.

Provides targeted search functions for currency regime, central bank
actions, trading restrictions, and market events.

Uses duckduckgo_search as the primary backend (free, no API key required)
and falls back to requests-based HTML scraping if unavailable.

All search functions are best-effort — they never raise exceptions to callers.
Failed queries return empty results and are silently logged.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import time


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    query_used: str


# ---------------------------------------------------------------------------
# In-memory cache (process lifetime)
# ---------------------------------------------------------------------------

_search_cache: Dict[str, List[SearchResult]] = {}


def clear_cache() -> None:
    """Clear the in-memory search cache (exposed for testing)."""
    _search_cache.clear()


# ---------------------------------------------------------------------------
# Search backends
# ---------------------------------------------------------------------------

def _try_duckduckgo(query: str) -> List[SearchResult]:
    """Try duckduckgo_search library. Returns [] on ImportError or any exception."""
    try:
        from ddgs import DDGS
    except ImportError:
        return []

    try:
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=5))
    except Exception:
        return []

    results: List[SearchResult] = []
    for item in raw:
        title = item.get("title", "")
        url = item.get("href", "")
        snippet = item.get("body", "")
        results.append(SearchResult(title=title, url=url, snippet=snippet, query_used=query))
    return results


def _try_requests_fallback(query: str) -> List[SearchResult]:
    """
    Fallback: use requests + html.parser to scrape DuckDuckGo HTML results.

    Used when duckduckgo_search is not installed or fails.
    """
    try:
        import requests
        from html.parser import HTMLParser
    except ImportError:
        return []

    url = "https://html.duckduckgo.com/html/"
    params = {"q": query}

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
    except Exception:
        return []

    # Simple parser to extract result snippets from DuckDuckGo HTML
    class DuckHTMLParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.results: List[SearchResult] = []
            self._in_result = False
            self._in_title = False
            self._in_snippet = False
            self._current_title = ""
            self._current_snippet = ""
            self._current_url = ""
            self._tag_stack: List[str] = []

        def handle_starttag(self, tag: str, attrs) -> None:
            self._tag_stack.append(tag)
            attrs_dict = dict(attrs)

            # DuckDuckGo result wrapper
            if tag == "div" and "class" in attrs_dict:
                classes = attrs_dict["class"].split()
                if "result" in classes or "results__item" in classes or "web-result" in classes:
                    self._in_result = True
                    self._current_title = ""
                    self._current_snippet = ""
                    self._current_url = ""

            # Title link
            if tag == "a" and self._in_result:
                if "result__a" in attrs_dict.get("class", "") or "result-title" in attrs_dict.get("class", ""):
                    self._in_title = True
                    self._current_url = attrs_dict.get("href", "")

            # Snippet
            if tag == "a" and self._in_result:
                if "result__snippet" in attrs_dict.get("class", ""):
                    self._in_snippet = True

            if tag == "span" and self._in_result:
                if "snippet" in attrs_dict.get("class", ""):
                    self._in_snippet = True

        def handle_endtag(self, tag: str) -> None:
            self._tag_stack.pop()
            if self._in_title and tag == "a":
                self._in_title = False
            if self._in_snippet and tag in ("a", "span"):
                self._in_snippet = False

        def handle_data(self, data: str) -> None:
            if self._in_title:
                self._current_title += data
            if self._in_snippet:
                self._current_snippet += data

        def handle_end(self) -> None:
            pass

    parser = DuckHTMLParser()
    try:
        parser.feed(resp.text)
    except Exception:
        return []

    # Since the HTML parser approach is fragile, use a simpler text extraction
    results: List[SearchResult] = []
    try:
        import re
        # Look for result blocks in the HTML
        # DuckDuckGo HTML pages have result items with specific structure
        lines = resp.text.split("\n")
        current_block: List[str] = []
        collecting = False

        for line in lines:
            if ('class="result"' in line or 'class="results__item"' in line
                    or 'class="web-result"' in line or 'data-testid="result"' in line):
                collecting = True
                current_block = [line]
            elif collecting:
                if '</div>' in line and 'result' not in line:
                    if current_block:
                        current_block.append(line)
                        block_text = " ".join(current_block)

                        # Extract title
                        title_match = re.search(r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*>([^<]+)</a>', block_text)
                        if not title_match:
                            title_match = re.search(r'<a[^>]*>([^<]+)</a>', block_text)
                        title = title_match.group(1) if title_match else ""

                        # Extract URL
                        url_match = re.search(r'<a[^>]*href="(https?://[^"]+)"', block_text)
                        url = url_match.group(1) if url_match else ""

                        # Extract snippet
                        snippet_match = re.search(r'<a[^>]*class="[^"]*result__snippet[^"]*"[^>]*>([^<]+)</a>', block_text)
                        if not snippet_match:
                            snippet_match = re.search(r'class="[^"]*snippet[^"]*"[^>]*>(.*?)</(?:a|span)>', block_text)
                        if not snippet_match:
                            snippet_match = re.search(r'<span[^>]*>(.*?)</span>', block_text)
                        snippet = snippet_match.group(1) if snippet_match else ""

                        # Clean HTML tags from snippet
                        snippet = re.sub(r'<[^>]+>', '', snippet).strip()

                        if title or snippet:
                            results.append(SearchResult(
                                title=title.strip(),
                                url=url.strip(),
                                snippet=snippet,
                                query_used=query
                            ))

                        current_block = []
                        collecting = False
                else:
                    current_block.append(line)
    except Exception:
        pass

    return results


def _search(query: str) -> List[SearchResult]:
    """
    Internal: try duckduckgo_search first, fall back to requests scraping.

    Results are cached by query string.
    """
    if query in _search_cache:
        return _search_cache[query]

    results = _try_duckduckgo(query)
    if not results:
        time.sleep(0.3)  # small delay before fallback
        results = _try_requests_fallback(query)

    _search_cache[query] = results
    return results


# ---------------------------------------------------------------------------
# Public API — targeted searches for currency intelligence
# ---------------------------------------------------------------------------

def search_currency_info(base: str, quote: str) -> List[SearchResult]:
    """
    Perform targeted web searches for a currency pair's regime and controls.

    Searches:
      1. "{base}/{quote} currency regime pegged fixed float"
      2. "{base} central bank intervention"
      3. "{quote} central bank intervention"
      4. "{base} currency capital controls trading restrictions"
      5. "{quote} currency capital controls trading restrictions"
      6. "{base} {quote} market holiday schedule"

    Returns a flat list of SearchResults from all queries.
    """
    all_results: List[SearchResult] = []

    queries = [
        f"{base}/{quote} exchange rate regime pegged managed float fixed",
    ]

    # Skip redundant searches if base == quote (rare but possible)
    if base != quote:
        queries.append(f"{base} central bank intervention forex policy")
        queries.append(f"{quote} central bank intervention forex policy")

    queries.append(f"{base} currency capital controls convertibility restrictions")
    queries.append(f"{base} {quote} forex market holidays trading calendar")

    seen_urls: set = set()
    for q in queries:
        for r in _search(q):
            if r.url and r.url not in seen_urls:
                seen_urls.add(r.url)
                all_results.append(r)

    return all_results


def search_central_bank_actions(currency: str) -> List[str]:
    """
    Search for recent central bank actions for a single currency code.

    Returns a list of relevant snippet strings (max 3).
    """
    queries = [
        f"{currency} central bank intervention 2025 2026",
        f"{currency} central bank forex policy 2026",
    ]

    snippets: List[str] = []
    seen: set = set()

    for q in queries:
        for r in _search(q):
            if r.snippet and r.snippet not in seen:
                seen.add(r.snippet)
                snippets.append(r.snippet)
            if len(snippets) >= 3:
                return snippets

    return snippets


def search_market_events(pair: str) -> List[str]:
    """
    Search for recent market events affecting a currency pair.

    Returns a list of relevant snippet strings (max 3).
    """
    queries = [
        f"{pair} forex market news 2025 2026",
        f"{pair} trading restrictions market closure",
    ]

    snippets: List[str] = []
    seen: set = set()

    for q in queries:
        for r in _search(q):
            if r.snippet and r.snippet not in seen:
                seen.add(r.snippet)
                snippets.append(r.snippet)
            if len(snippets) >= 3:
                return snippets

    return snippets
