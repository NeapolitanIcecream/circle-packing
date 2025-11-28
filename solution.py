from __future__ import annotations

from typing import Iterable, List, Tuple


def pack_circles() -> Iterable[Tuple[float, float, float]]:
    """
    Return a very simple baseline circle packing in the unit square.

    The layout is a 2×2 grid of circles. In this baseline implementation all
    circles happen to share the same radius r = 0.25, are fully contained in
    the unit square [0, 1] × [0, 1], and do not overlap (they only touch at
    most).

    This function is intentionally simple and deterministic so that it can serve
    as a starting point for evolutionary improvements. Candidate solutions are
    free to use different radii per circle; the evaluator will compute the
    total packed area from each circle's individual radius.
    """
    r = 0.25
    centers = [
        (0.25, 0.25),
        (0.75, 0.25),
        (0.25, 0.75),
        (0.75, 0.75),
    ]
    circles: List[Tuple[float, float, float]] = [(x, y, r) for x, y in centers]
    return circles

