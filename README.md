# Wiki Optimize

Find the shortest click-path between any two Wikipedia articles using **Bidirectional BFS** over the official MediaWiki API.

---

## Overview

Wikipedia is a massive graph:
- **Nodes** are encyclopedia articles.
- **Edges** are the internal hyperlinks between them.

Wiki Optimize answers the question: *"What is the fewest number of clicks needed to get from Article A to Article B?"*

For example, from **"Python (programming language)"** to **"Guido van Rossum"** might be just 1 click if the Python article links directly to Guido's page.

---

## Installation

### 1. Clone or download the project

```bash
# If using git:
git clone <repo-url>
cd Wiki_Optimize

# Or just navigate to the folder:
cd path/to/Wiki_Optimize
```

### 2. (Recommended) Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

The only dependency is `requests` for HTTP calls to the Wikipedia API.

---

## Usage

```bash
python main.py
```

You will be prompted for two article titles:

```
============================================================
  Wiki Optimize — Wikipedia Shortest Path Finder
  Uses Bidirectional BFS over the MediaWiki API
============================================================

Enter start article:  Albert Einstein
Enter target article: Nobel Prize
```

### Example output

```
[BiDir BFS] Searching 'Albert Einstein' → 'Nobel Prize' ...
[BiDir BFS] Limit: max_nodes=5000
[BiDir BFS] Meeting node: 'Nobel Prize' after 1 nodes explored.

------------------------------------------------------------
Shortest path found!  (1 click)
------------------------------------------------------------
  START -> Albert Einstein
 TARGET -> Nobel Prize
------------------------------------------------------------
Path:   Albert Einstein -> Nobel Prize
Clicks: 1
------------------------------------------------------------
```

### Same article

```
Enter start article:  Python (programming language)
Enter target article: Python (programming language)

Start and target are the same article!
  Python (programming language)
Clicks: 0
```

### No path found

```
Enter start article:  Very Obscure Article
Enter target article: Another Obscure Article

No path found from 'Very Obscure Article' to 'Another Obscure Article'
The search reached its node limit without finding
a connection. Try increasing MAX_NODES, or
check that both article titles are spelled correctly.
```

---

## Configuration

At the top of [main.py](main.py) you can adjust two constants:

| Constant | Default | Description |
|---|---|---|
| `MAX_NODES` | `5000` | Stop after exploring this many articles (both frontiers combined) |
| `VERBOSE` | `True` | Print progress every 100 nodes |

Increase `MAX_NODES` to search harder; decrease it to get faster (but potentially incomplete) results.

---

## Project Structure

```
Wiki_Optimize/
├── main.py            # CLI entry point — reads input, prints result
├── wikipedia_api.py   # MediaWiki API calls, pagination, in-memory cache
├── bfs.py             # BFS algorithm + path reconstruction
├── utils.py           # Title normalization + namespace filtering
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

### Module responsibilities

**`utils.py`**
- `normalize_title(title)` — strips whitespace, replaces underscores with spaces, capitalises first letter.
- `is_article(title)` — returns `False` for non-article namespaces like `File:`, `Category:`, `Talk:`, etc.

**`wikipedia_api.py`**
- `get_links(title)` — outgoing links via MediaWiki API `prop=links&plnamespace=0`, with pagination and in-memory cache.
- `get_backlinks(title)` — incoming links via `prop=linkshere`, used by the backward half of bidirectional BFS.

**`bfs.py`**
- `bidirectional_bfs(start, target, get_links_fn, get_backlinks_fn, ...)` — runs two BFS frontiers (forward from start, backward from target) until they meet; returns the shortest path.
- `_expand_frontier(...)` — expands one frontier by one level using either `get_links` or `get_backlinks`.
- `_reconstruct_bidir_path(...)` — stitches the forward and backward parent chains into one path, deduplicating the meeting node and collapsing same-article nodes that differ only by capitalization (e.g. "Lebron James" vs "LeBron James").

**`main.py`**
- Reads user input, calls `bidirectional_bfs`, and pretty-prints the result.

---

## Algorithm Explained

### Why bidirectional BFS?

BFS explores the graph **level by level**, so the first time the target is reached, the path is shortest. **Bidirectional BFS** runs two BFS searches at once—forward from the start (following outgoing links) and backward from the target (following incoming links via the API’s “links here”). The two frontiers expand until a node appears in both; the path is then stitched from start → meeting node → target. For a path of length *d*, each side only needs to go about *d*⁄2 steps, so total work is much smaller than one-directional BFS.

### Path reconstruction and deduplication

- The forward and backward parent maps are combined at the meeting node. If the same node would appear at the boundary (left end of right chain = right end of left chain), it is not repeated.
- Consecutive path nodes that refer to the **same article** but with different capitalization (e.g. user input "Lebron James" vs API "LeBron James") are collapsed into one step so the printed path does not show duplicates.

### Optimisations in this implementation

| Technique | Benefit |
|---|---|
| Bidirectional search | Far fewer nodes explored than one-directional BFS for the same path length |
| Parent maps as visited sets | O(1) cycle detection; no re-exploring nodes |
| In-memory cache | Each Wikipedia page (links and backlinks) is fetched at most once per run |
| `plnamespace=0` | API filters non-article links server-side |
| `is_article()` | Client-side filter for namespace edge cases |
| `max_nodes` limit | Prevents unbounded runtime on distant or weakly connected articles |

---

## Limitations

- **English Wikipedia only** — the API URL points to `en.wikipedia.org`. Change `API_URL` in `wikipedia_api.py` to use another language edition.
- **Rate limits** — Wikipedia asks bots to be polite. The program uses a persistent `requests.Session` and a proper `User-Agent` header to stay within acceptable usage.
- **Exploration cap** — Very distant or isolated articles may exceed `MAX_NODES`. Raise that constant if needed.
- **Live data** — Results depend on the current state of Wikipedia, which changes constantly.
