## Circle Packing Example

This directory contains a minimal **circle packing** benchmark used to test and demonstrate Loreley's evaluation pipeline.
The problem is inspired by the classical circle packing problem in geometry, where the goal is to arrange circles without overlap to maximise the covered area (see `https://en.wikipedia.org/wiki/Circle_packing`).

---

## Problem definition

- **Container**: the closed unit square \([0, 1] × [0, 1]\).
- **Discs**: a finite set of circles. Each circle \(i\) has its own centre \((x_i, y_i)\) and radius \(r_i > 0\); radii do **not** have to be equal.
- **Decision variables**: the list of triples \((x_i, y_i, r_i)\) for all circles.
- **Constraints**:
  - Every circle must lie entirely inside the unit square.
  - No two circles may overlap (they may touch).
- **Objective**: **maximise packing density**, i.e. the ratio of total circle area to the container area.
  - For the unit square the container area is 1.0, so the packing density is simply:
    - `packing_density = sum(pi * r**2 for each circle)`

---

## Solution interface (`solution.py`)

Your solution must live in [`solution.py`](solution.py) and expose a single function:

```python
from typing import Iterable, Tuple

def pack_circles() -> Iterable[Tuple[float, float, float]]:
    """Return an iterable of (x, y, r) triples for circles in the unit square."""
```

Each triple `(x, y, r)` represents a circle with centre `(x, y)` and radius `r`.
The evaluator treats each triple as an independent circle and **allows different circles to have different radii**; it does **not** require a shared global radius. It will validate:

- All elements are length-3 iterables of real numbers.
- `r > 0` for every circle.
- Circles stay within the unit square: `r <= x <= 1 - r` and `r <= y <= 1 - r`.
- No two circles overlap: the distance between any pair of centres is at least the sum of their radii (within a small numerical tolerance).

If any of these checks fail, the evaluation will raise an error instead of returning metrics.

---

## Evaluation (`evaluate.py`)

The file [`evaluate.py`](evaluate.py) implements an **evaluation plugin** compatible with
`loreley.core.worker.evaluator.Evaluator`.

At a high level the plugin will:

1. Locate `examples/circle-packing/solution.py` inside the evaluated git worktree.
2. Load the `pack_circles()` function directly from that file using `importlib`.
3. Call `pack_circles()` to obtain the list of circles.
4. Perform the geometric validity checks described above.
5. Compute:
   - `packing_density` – main objective (higher is better).
   - `num_circles` – number of circles (secondary metric, higher is better).
6. Return an `EvaluationResult`-compatible mapping with:
   - A human-readable `summary`.
   - The two metrics above.
   - A list of `tests_executed`.
   - Textual `logs` describing what happened.

The evaluator uses **Loguru** for structured logging and **Rich** for coloured console output,
consistent with the rest of the Loreley codebase.

---

## Integrating with Loreley

To use this example with Loreley's worker evaluator, point the evaluator to this directory and plugin:

1. Make sure your worker process runs from the repository root (the directory that contains `loreley/` and `examples/`).
2. Configure the following environment variables:

   - `WORKER_EVALUATOR_PYTHON_PATHS=/path/to/your/loreley/examples/circle-packing`
   - `WORKER_EVALUATOR_PLUGIN=evaluate:plugin`

   You can set multiple search paths in `WORKER_EVALUATOR_PYTHON_PATHS` by separating them with your OS-specific path separator (e.g. `:` on Unix).

3. Start the worker as usual, for example:

   ```bash
   uv run python script/run_worker.py
   ```

Whenever Loreley schedules a job whose worktree contains a `solution.py` in this directory, the
evaluator will load it and compute circle-packing metrics that MAP-Elites can optimise.

---

## Local quick test

You can also run the evaluator directly from this directory without starting the full worker:

```bash
uv run python examples/circle-packing/evaluate.py
```

This will treat the repository root as the worktree, load the current `solution.py`, and print a
summary of the computed metrics to the console using Rich formatting.


