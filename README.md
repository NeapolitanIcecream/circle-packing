## Circle Packing Example

This repository contains a minimal **circle packing** benchmark.
The problem is inspired by the classical circle packing problem in geometry, where the goal
is to arrange circles without overlap to maximise the covered area
(see `https://en.wikipedia.org/wiki/Circle_packing`).

---

## Problem definition

- **Container**: the closed unit square \([0, 1] × [0, 1]\).
- **Discs**: a finite set of circles. Each circle \(i\) has its own centre \((x_i, y_i)\)
  and radius \(r_i > 0\); radii do **not** have to be equal.
- **Decision variables**: the list of triples \((x_i, y_i, r_i)\) for all circles.
- **Constraints**:
  - Every circle must lie entirely inside the unit square.
  - No two circles may overlap (they may touch).
- **Objective**: **maximise packing density**, i.e. the ratio of total circle area to the
  container area.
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
Different circles may have different radii; there is no global radius parameter.

Implementations are expected to satisfy:

- All elements are length-3 iterables of real numbers.
- `r > 0` for every circle.
- Circles stay within the unit square: `r <= x <= 1 - r` and `r <= y <= 1 - r`.
- No two circles overlap: the distance between any pair of centres is at least the sum
  of their radii (within a small numerical tolerance).

Evaluation details and Loreley integration are documented in
`examples/circle_packing_env/README.md` in the parent repository.

