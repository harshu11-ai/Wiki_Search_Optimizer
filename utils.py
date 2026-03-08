# utils.py
# Helper functions for title normalization and namespace filtering.
# Wikipedia article titles need to be normalized for consistent API lookups,
# and we need to exclude non-article namespaces (e.g. File:, Category:) from
# the BFS graph so we only traverse real encyclopedia articles.

# Namespaces that are NOT regular encyclopedia articles.
# Any link whose title starts with one of these prefixes is skipped.
EXCLUDED_PREFIXES = (
    "File:",
    "Talk:",
    "Category:",
    "Special:",
    "Wikipedia:",
    "Portal:",
    "Template:",
    "Help:",
    "User:",
    "MediaWiki:",
    "Module:",
    "Draft:",
    "WP:",
    "Image:",
    "Book:",
    "TimedText:",
    "Gadget:",
)


def normalize_title(title: str) -> str:
    """Return a canonical Wikipedia article title.

    - Strips leading/trailing whitespace.
    - Replaces underscores with spaces (the API accepts both, but spaces are
      the canonical form used in display and for consistent cache keys).
    - Upper-cases only the very first character, leaving the rest intact
      (Wikipedia titles are case-sensitive after the first letter).

    Example:
        normalize_title("albert_einstein") -> "Albert einstein"
        normalize_title("  Python_(programming_language)  ") -> "Python (programming language)"
    """
    title = title.strip().replace("_", " ")
    if title:
        # Only capitalize the first character; do not alter the rest.
        title = title[0].upper() + title[1:]
    return title


def is_article(title: str) -> bool:
    """Return True if *title* refers to a regular encyclopedia article.

    Returns False for any title that begins with a known non-article namespace
    prefix (checked case-insensitively so "file:" is also excluded).

    Example:
        is_article("Albert Einstein")    -> True
        is_article("File:Photo.jpg")     -> False
        is_article("Category:Physics")   -> False
    """
    lower = title.lower()
    for prefix in EXCLUDED_PREFIXES:
        if lower.startswith(prefix.lower()):
            return False
    return True
