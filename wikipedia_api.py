# wikipedia_api.py
# Responsible for all communication with the Wikipedia MediaWiki API.
#
# Design notes:
#   - We use the official MediaWiki Action API (no HTML scraping).
#   - Outgoing links (get_links):  prop=links&plnamespace=0   — what this page links TO.
#   - Incoming links (get_backlinks): prop=linkshere&lhnamespace=0 — what links TO this page.
#     get_backlinks is needed by the backward frontier of bidirectional BFS.
#   - We also run each title through is_article() as a second filter to
#     catch any edge cases the namespace filter might miss.
#   - Pagination: the API returns up to 500 links per request. If a page has
#     more links, the response includes a "continue" block with a continuation
#     token. We loop until there is no more continuation token.
#   - In-memory cache: separate _cache and _backlinks_cache store results for
#     the lifetime of one program run, so we never fetch the same page twice.

import requests
from utils import normalize_title, is_article

# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------

API_URL = "https://en.wikipedia.org/w/api.php"

# Wikipedia's bot policy requires a descriptive User-Agent.
# Format: <tool-name>/<version> (<contact or description>)
USER_AGENT = "WikiOptimize/1.0 (educational BFS shortest-path project)"

# Shared session reuses TCP connections, which is faster and kinder to the server.
_session = requests.Session()
_session.headers.update({"User-Agent": USER_AGENT})

# Outgoing links cache: title -> list of articles this page links TO.
_cache: dict[str, list[str]] = {}

# Incoming links cache: title -> list of articles that link TO this page.
# Used by the backward frontier of bidirectional BFS.
_backlinks_cache: dict[str, list[str]] = {}


# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------

def get_links(title: str) -> list[str]:
    """Return a list of valid outgoing article links for a Wikipedia page.

    Uses the MediaWiki API with prop=links to retrieve internal wikilinks.
    Handles multi-page API responses (pagination) automatically.
    Results are cached so each page is only fetched once per program run.

    Args:
        title: The Wikipedia article title (e.g. "Albert Einstein").

    Returns:
        A list of article titles that this page links to.
        Returns an empty list if the page does not exist or has no links.

    Raises:
        requests.RequestException: On network errors or non-2xx HTTP responses.
    """
    title = normalize_title(title)

    # Return cached result if available.
    if title in _cache:
        return _cache[title]

    links: list[str] = []

    # Base query parameters — constant across all continuation requests.
    params = {
        "action": "query",
        "titles": title,
        "prop": "links",
        "pllimit": "max",    # Fetch up to 500 links per request (API maximum).
        "plnamespace": "0",  # Namespace 0 = main article namespace only.
        "format": "json",
        "formatversion": "2",  # Cleaner JSON structure (no numeric page IDs as keys).
    }

    # Pagination loop: keep requesting until the API has no more data.
    while True:
        response = _session.get(API_URL, params=params, timeout=15)
        response.raise_for_status()  # Raise HTTPError on 4xx/5xx responses.
        data = response.json()

        # Navigate to the page data.
        pages = data.get("query", {}).get("pages", [])

        for page in pages:
            # "missing" key is present when the article does not exist.
            if page.get("missing"):
                break

            # Each link entry is {"ns": 0, "title": "Some Article"}.
            for link_entry in page.get("links", []):
                link_title = link_entry.get("title", "")
                # Apply our own namespace filter as a second safety check.
                if link_title and is_article(link_title):
                    links.append(link_title)

        # Check for a continuation token to fetch the next batch.
        if "continue" in data:
            # Merge the continuation parameters into our request params.
            params.update(data["continue"])
        else:
            # No more pages — we have all the links.
            break

    # Store in cache before returning.
    _cache[title] = links
    return links


def get_backlinks(title: str) -> list[str]:
    """Return a list of article titles that contain a link TO the given page.

    This is the reverse of get_links(). It uses the MediaWiki API with
    prop=linkshere to find incoming links (also called "backlinks").
    Used by the backward frontier of bidirectional BFS.

    Handles multi-page API responses (pagination) automatically.
    Results are cached so each page is only fetched once per program run.

    Args:
        title: The Wikipedia article title (e.g. "Nobel Prize").

    Returns:
        A list of article titles that link TO this page.
        Returns an empty list if the page does not exist or has no backlinks.

    Raises:
        requests.RequestException: On network errors or non-2xx HTTP responses.
    """
    title = normalize_title(title)

    # Return cached result if available.
    if title in _backlinks_cache:
        return _backlinks_cache[title]

    backlinks: list[str] = []

    # Base query parameters — constant across all continuation requests.
    params = {
        "action": "query",
        "titles": title,
        "prop": "linkshere",      # "What links here" — incoming links.
        "lhlimit": "max",         # Fetch up to 500 backlinks per request.
        "lhnamespace": "0",       # Namespace 0 = main article namespace only.
        "format": "json",
        "formatversion": "2",
    }

    # Pagination loop: identical structure to get_links().
    # The continuation token key is "lhcontinue" (inside data["continue"]).
    # params.update(data["continue"]) picks it up automatically.
    while True:
        response = _session.get(API_URL, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        pages = data.get("query", {}).get("pages", [])

        for page in pages:
            if page.get("missing"):
                break

            # Each linkshere entry is {"ns": 0, "title": "Some Article"}.
            for lh_entry in page.get("linkshere", []):
                lh_title = lh_entry.get("title", "")
                if lh_title and is_article(lh_title):
                    backlinks.append(lh_title)

        if "continue" in data:
            params.update(data["continue"])
        else:
            break

    _backlinks_cache[title] = backlinks
    return backlinks


def clear_cache() -> None:
    """Clear both in-memory link caches (useful for testing)."""
    _cache.clear()
    _backlinks_cache.clear()
