# AI Puzzle Studio

[![Automated verification](https://github.com/Ahmed-Mohamed-610/ai-puzzle-studio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Ahmed-Mohamed-610/ai-puzzle-studio/actions/workflows/ci.yml) · [Open live demo](https://ahmed-mohamed-610.github.io/portfolio/demos/ai-puzzle-studio/)

**An interactive exploration of informed and uninformed search, constraint propagation, and reproducible algorithm metrics.**

A portfolio project by Ahmed Khater, developed from original Python 8-puzzle and Sudoku coursework in Intelligent Systems. This revision keeps the underlying graph-search and constraint-satisfaction ideas, repairs the original heuristic and mutation pitfalls, provides a dependency-free Python reference and adds a fully client-side algorithm visualizer.

![8-puzzle search and measured playback](docs/screenshots/04-cover.jpg)

## Explore the lab

- **8-puzzle:** compare breadth-first search (BFS), bounded depth-first search (DFS), and A* with a Manhattan distance heuristic. Try an editable starting board, a solvable shuffle, or a deliberately unsolvable state; see measured expansion counts, peak frontier, runtime, and an animated, navigable solution path. Select any successful method in the results table to replay that method’s path.
- **Sudoku:** configure any 9×9 board or choose one of three presets. AC-3 prunes inconsistent domains; MRV-guided backtracking propagates constraints on isolated copies. Inferred cells are visually distinguished from givens, with actual propagation logs and counters, separate branch diagnostics, conflict highlighting, and optional uniqueness checking (up to two solutions).
- Each browser solver runs in its own independently cancellable Web Worker. Switching tabs or resetting one does not cancel the other. There is no server-side solver, login, analytics, or external API. Everything runs locally in the browser after the static assets load.

## Run

**Browser (no package installation):**

```bash
python -m http.server 8000 -d demo
```

Open http://localhost:8000. Serve over HTTP; opening the HTML file directly may block module workers.

**Python reference (Python 3.10+, standard library only):**

```bash
python python/puzzle_solver.py puzzle --method astar
python python/puzzle_solver.py puzzle --method bfs --board 125340678
python python/puzzle_solver.py sudoku --check-uniqueness
```

`0` denotes the blank or unfilled cell. The original 8-puzzle goal is `012345678`, with blank at the top-left. JSON results contain actual paths/solutions, statuses and measured metrics.

## Measured example, not a generalized speed claim

For the original starting state `125340678`, the browser comparison produced:

| Strategy | Moves | Expanded | Peak frontier |
| --- | ---: | ---: | ---: |
| BFS | 3 | 11 | 12 |
| DFS (depth cap 18) | 3 | 8,822 | 17 |
| A* | 3 | 4 | 4 |

Expansion counts include the goal. The A* and BFS move counts are equal on this uniform-cost problem; A* expanded fewer nodes for this particular board. DFS is intentionally bounded and is not guaranteed to find the shortest solution (or find any within its cap). Tie-breaking can differ between JS and Python, so exact exploration counts may differ. Time depends on hardware and browser.

The classic Sudoku preset was solved without a search branch after 9,372 arc checks and 408 prunes (51 additional values). More difficult presets use branching. By default this solver seeks the **first valid solution**. With optional uniqueness checking enabled, it continues until it proves exactly one solution, discovers at least two, or reaches its branch cap. If the search is capped, uniqueness remains explicitly unknown even if a valid solution was found. Both solvers explicitly report search-limit outcomes separately from proven impossibility.

## Architecture

```text
demo/
  index.html         accessible solver interface
  style.css          responsive layout
  app.mjs            edit, benchmark, trace, playback controls
  algorithms.mjs     pure graph search and Sudoku CSP kernels
  worker.mjs         non-blocking solver execution
python/
  puzzle_solver.py   standard-library reference and CLI
tests/
  algorithms.test.mjs   Node algorithm regression tests
  test_python.py        Python reference regression tests
  browser_smoke.py      optional real Chromium interaction checks
docs/screenshots/       screenshots captured from working application
```

## Tests

```bash
npm test
python -m unittest discover -s tests -p 'test_*.py' -v
```

Node 20+ required for JavaScript tests. Verified locally: **13 JavaScript tests and six Python tests passed**. No npm dependencies required.

Optional browser smoke test (requires Python Playwright and Chromium):

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

Alternatively set `CHROMIUM_PATH` to an installed Chromium binary. Verified actual Chromium at 1440×1100 desktop and 390×844 mobile: comparison and per-strategy playback, stopping search, independent solver jobs, keyboard navigation, unsolvable parity, Sudoku uniqueness and conflicting inputs, and no page errors or horizontal overflow. Tests capture real screenshots.

## Screenshots

### 8-puzzle strategy comparison
![Search experiment](docs/screenshots/01-search.jpg)

### Sudoku constraint propagation
![Sudoku solved with trace](docs/screenshots/02-sudoku.jpg)

### Mobile layout
![Mobile screenshot](docs/screenshots/03-mobile.jpg)

## Engineering notes

- The original Manhattan calculation accepts integers consistently; A* skips stale queue entries and records parents per node.
- Parity validation prevents expensive search of provably impossible 8-puzzle permutations.
- BFS uses a queue head index and clears consumed references, DFS a stack and A* a binary priority heap. Sparse arrays and invalid search limits are rejected.
- Sudoku branches clone their domain state, preventing a failed forward check from corrupting the next candidate.
- Metrics come from actual runs, not hard-coded interface values. Capped propagation and branch traces do not cap the reported totals; branch decisions remain visible even after the main trace fills.
- Original local coursework files are preserved unchanged; this repository contains the corrected implementation and educational visualizer.
