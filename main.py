# main.py
# Entry point for Wiki Optimize.
#
# Usage:
#   python main.py
#
# The program asks for a start and target Wikipedia article, then uses
# bidirectional BFS over the MediaWiki API to find the shortest click-path.

import sys

from wikipedia_api import get_links, get_backlinks
from bfs import bidirectional_bfs
from utils import normalize_title


# ------------------------------------------------------------------
# Configuration — tweak these to trade speed vs. search coverage.
# ------------------------------------------------------------------

# Stop after exploring this many Wikipedia articles total (both frontiers).
MAX_NODES = 5_000

# Print progress updates during the search.
VERBOSE = True

# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def print_separator(char: str = "-", width: int = 60) -> None:
    print(char * width)


def print_result(path: list[str] | None, start: str, target: str) -> None:
    """Print the BFS result in a human-friendly format."""
    print_separator()

    if path is None:
        print(f"No path found from '{start}' to '{target}'")
        print(f"The search reached its node limit without finding")
        print(f"a connection. Try increasing MAX_NODES, or")
        print(f"check that both article titles are spelled correctly.")
        print_separator()
        return

    clicks = len(path) - 1

    if clicks == 0:
        print(f"Start and target are the same article!")
        print(f"  {path[0]}")
    else:
        print(f"Shortest path found!  ({clicks} click{'s' if clicks != 1 else ''})")
        print_separator()
        # Print each step with an arrow connector.
        for i, title in enumerate(path):
            if i == 0:
                prefix = "  START -> "
            elif i == len(path) - 1:
                prefix = " TARGET -> "
            else:
                prefix = f"  [{i:>2}]   -> "
            print(f"{prefix}{title}")

    print_separator()
    print(f"Path:   {' -> '.join(path)}")
    print(f"Clicks: {clicks}")
    print_separator()


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

def main() -> None:
    print_separator("=")
    print("  Wiki Optimize — Wikipedia Shortest Path Finder")
    print("  Uses Bidirectional BFS over the MediaWiki API")
    print_separator("=")
    print()

    # --- Get user input ---
    try:
        raw_start = input("Enter start article:  ").strip()
        raw_target = input("Enter target article: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        sys.exit(0)

    if not raw_start or not raw_target:
        print("Error: article titles cannot be empty.")
        sys.exit(1)

    start = normalize_title(raw_start)
    target = normalize_title(raw_target)

    print()
    print(f"  Start  : {start}")
    print(f"  Target : {target}")
    print()

    # --- Run bidirectional BFS ---
    try:
        path = bidirectional_bfs(
            start=start,
            target=target,
            get_links_fn=get_links,
            get_backlinks_fn=get_backlinks,
            max_nodes=MAX_NODES,
            verbose=VERBOSE,
        )
    except KeyboardInterrupt:
        print("\n\nSearch interrupted by user.")
        sys.exit(0)

    # --- Print result ---
    print()
    print_result(path, start, target)


if __name__ == "__main__":
    main()
