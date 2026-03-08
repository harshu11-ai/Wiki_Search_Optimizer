# bfs.py

from __future__ import annotations

from collections import deque
from typing import Callable

from utils import normalize_title

# ===========================================================================
# Bidirectional BFS
# ===========================================================================

def bidirectional_bfs(
    start: str,
    target: str,
    get_links_fn: Callable[[str], list[str]],
    get_backlinks_fn: Callable[[str], list[str]],
    max_nodes: int = 5_000,
    verbose: bool = True,
) -> list[str] | None:
    """Find the shortest path between two Wikipedia articles using bidirectional BFS.

    The search stops as soon as a node appears in both visited sets (a "meeting
    node").

    Args:
        start:             Title of the starting Wikipedia article.
        target:            Title of the destination Wikipedia article.
        get_links_fn:      Returns outgoing links for an article (forward search).
        get_backlinks_fn:  Returns incoming links for an article (backward search).
        max_nodes:         Abandon search after exploring this many articles total.
        verbose:           Print progress updates every 100 nodes explored.

    Returns:
        Shortest path as [start, ..., target], or None if not found within limits.

    Example:
        path = bidirectional_bfs("Albert Einstein", "Nobel Prize",
                                 get_links, get_backlinks)
        # -> ["Albert Einstein", "Nobel Prize"]   (1 click)
    """
    start = normalize_title(start)
    target = normalize_title(target)

    if start == target:
        return [start]

    # Each parent dict doubles as the "visited" set for its side.
    # parent_fwd[node] = the node we arrived from while searching FORWARD.
    # parent_bwd[node] = the node we arrived from while searching BACKWARD.
    # None marks the seed of each search (start for fwd, target for bwd).
    parent_fwd: dict[str, str | None] = {start: None}
    parent_bwd: dict[str, str | None] = {target: None}

    # Current-level frontiers: the set of nodes whose neighbours to expand next.
    frontier_fwd: set[str] = {start}
    frontier_bwd: set[str] = {target}

    nodes_explored = 0

    if verbose:
        print(f"[BiDir BFS] Searching '{start}' → '{target}' ...")
        print(f"[BiDir BFS] Limit: max_nodes={max_nodes}")

    # Keep searching while both sides still have nodes to explore.
    # If either frontier empties, that side of the graph is exhausted.
    while frontier_fwd and frontier_bwd:
        if nodes_explored >= max_nodes:
            if verbose:
                print(f"[BiDir BFS] Reached node limit ({max_nodes}). Stopping.")
            break

        # Always expand the SMALLER frontier.
        # This keeps both sides roughly the same depth and minimises total work.
        if len(frontier_fwd) <= len(frontier_bwd):
            frontier_fwd, nodes_explored = _expand_frontier(
                frontier_fwd, parent_fwd, get_links_fn, nodes_explored, verbose, "FWD"
            )
            # Check whether any newly added forward node is already known to the
            # backward search — that node is a "meeting point".
            meeting = frontier_fwd & parent_bwd.keys()
        else:
            frontier_bwd, nodes_explored = _expand_frontier(
                frontier_bwd, parent_bwd, get_backlinks_fn, nodes_explored, verbose, "BWD"
            )
            # Check whether any newly added backward node is already known to the
            # forward search.
            meeting = frontier_bwd & parent_fwd.keys()

        if meeting:
            meeting_node = next(iter(meeting))
            if verbose:
                print(f"[BiDir BFS] Meeting node: '{meeting_node}' "
                      f"after {nodes_explored} nodes explored.")
            return _reconstruct_bidir_path(parent_fwd, parent_bwd, start, target, meeting_node)

    if verbose:
        print(f"[BiDir BFS] Search ended. Explored {nodes_explored} nodes. No path found.")
    return None


def _expand_frontier(
    frontier: set[str],
    parent_map: dict[str, str | None],
    get_fn: Callable[[str], list[str]],
    nodes_explored: int,
    verbose: bool,
    label: str,
) -> tuple[set[str], int]:
    """Expand one BFS frontier by one level.

    For every node in *frontier*, fetch its neighbours via *get_fn*.
    Neighbours not yet in *parent_map* are added to *next_frontier* and
    recorded in *parent_map* (marking them visited and storing their parent).

    Args:
        frontier:      Current level — nodes whose neighbours to fetch.
        parent_map:    Visited set + parent tracker for this BFS side.
                       Modified in place.
        get_fn:        get_links (forward) or get_backlinks (backward).
        nodes_explored: Running count of articles fetched so far.
        verbose:       Whether to print progress.
        label:         "FWD" or "BWD" for readable log output.

    Returns:
        (next_frontier, updated_nodes_explored)
    """
    next_frontier: set[str] = set()

    for node in frontier:
        nodes_explored += 1

        if verbose and nodes_explored % 100 == 0:
            print(f"[BiDir-{label}] Explored {nodes_explored} nodes | "
                  f"Frontier size: {len(frontier)} | "
                  f"Last: '{node}'")

        try:
            neighbors = get_fn(node)
        except Exception as exc:
            if verbose:
                print(f"[BiDir-{label}] Warning: could not fetch '{node}': {exc}")
            continue

        for neighbor in neighbors:
            if neighbor in parent_map:
                continue  # Already visited by this side — skip.

            # Record the parent and add to the next frontier.
            parent_map[neighbor] = node
            next_frontier.add(neighbor)

    return next_frontier, nodes_explored


def _reconstruct_bidir_path(
    parent_fwd: dict[str, str | None],
    parent_bwd: dict[str, str | None],
    start: str,
    target: str,
    meeting: str,
) -> list[str]:
    """Stitch the forward and backward parent chains into a single path.

    Args:
        parent_fwd: Forward parent map  (start → ... → meeting).
        parent_bwd: Backward parent map (target → ... → meeting).
        start:      Origin article.
        target:     Destination article.
        meeting:    The node where both searches met.

    Returns:
        Complete path [start, ..., meeting, ..., target].
    """
    # --- Left side: walk parent_fwd from meeting back to start, then reverse.
    left: list[str] = []
    node: str | None = meeting
    while node != start:
        left.append(node)          # type: ignore[arg-type]
        node = parent_fwd[node]
    left.append(start)
    left.reverse()                 # left = [start, ..., meeting]

    # --- Edge case: meeting IS the target (forward search reached target directly).
    # target has no parent_bwd entry (it is the backward seed), so skip right side.
    if meeting == target:
        return left

    # --- Right side: walk parent_bwd from the node after meeting forward to target.
    #
    # parent_bwd[X] = Y means the backward BFS reached X FROM Y, where Y is
    # CLOSER to target (the backward search fans out from target via incoming
    # links, so each parent step moves toward target, not away from it).
    #
    # Walking parent_bwd[meeting] → ... → target therefore already produces
    # the nodes in the correct left-to-right order — no reverse needed.
    right: list[str] = []
    node = parent_bwd[meeting]     # first hop after meeting, toward target
    while node != target:
        right.append(node)         # type: ignore[arg-type]
        node = parent_bwd[node]
    right.append(target)           # right = [node_after_meeting, ..., target] ✓

    # Avoid duplicating the meeting node when left ends with it and right starts with it.
    raw = left + right[1:] if (right and left and left[-1] == right[0]) else left + right

    # Collapse consecutive nodes that are the same article (different capitalization).
    deduped: list[str] = [raw[0]]
    for node in raw[1:]:
        if node.lower() != deduped[-1].lower():
            deduped.append(node)
    return deduped
