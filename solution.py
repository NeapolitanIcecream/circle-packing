from __future__ import annotations

import math
from typing import Iterable, List, Sequence, Tuple


# Small safety buffer to keep circles strictly inside and non-overlapping.
EPS = 1e-4


def _euclidean(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.hypot(dx, dy)


def _sum_radii(circles: Sequence[Tuple[float, float, float]]) -> float:
    return sum(r for _, _, r in circles)


def _valid(circles: Sequence[Tuple[float, float, float]]) -> bool:
    for x, y, r in circles:
        if r <= 0 or x - r < 0 or x + r > 1 or y - r < 0 or y + r > 1:
            return False
    for i in range(len(circles)):
        xi, yi, ri = circles[i]
        for j in range(i + 1, len(circles)):
            xj, yj, rj = circles[j]
            if _euclidean((xi, yi), (xj, yj)) < ri + rj - EPS:
                return False
    return True


def _min_boundary_margin(x: float, y: float) -> float:
    return min(x, 1 - x, y, 1 - y)


def _min_pair_half_distance(points: Sequence[Tuple[float, float]]) -> float:
    if len(points) < 2:
        return 0.5
    min_dist = 1.0
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            dist = _euclidean(points[i], points[j])
            if dist < min_dist:
                min_dist = dist
    return 0.5 * min_dist


def _grid_jitter_seed(n: int) -> List[Tuple[float, float, float]]:
    """
    Deterministic 5x6 grid shrunk toward the centre, then uniformly inflated.
    """
    rows, cols = 5, 6
    step_x = 1.0 / (cols + 1)
    step_y = 1.0 / (rows + 1)

    points: List[Tuple[float, float]] = []
    for r in range(rows):
        for c in range(cols):
            x = (c + 1) * step_x
            y = (r + 1) * step_y
            # Pull slightly toward centre to reduce boundary pressure.
            x = x + (0.5 - x) * 0.12
            y = y + (0.5 - y) * 0.12
            points.append((x, y))

    # Prefer central points first, discard extras deterministically.
    points.sort(key=lambda p: abs(p[0] - 0.5) + abs(p[1] - 0.5))
    chosen = points[:n]

    min_boundary = min(_min_boundary_margin(x, y) for x, y in chosen)
    min_pair = _min_pair_half_distance(chosen)
    r = max(min(min_boundary, min_pair) - EPS, EPS)

    return [(x, y, r) for x, y in chosen]


def _hex_centers(n: int) -> List[Tuple[float, float]]:
    """
    Hex-like lattice inside the square, trimmed to n centres.
    """
    best_cols = 5
    best_rows = math.ceil(n / best_cols)
    best_r = 0.0
    max_cols = max(6, int(math.ceil(math.sqrt(n))) + 5)

    for cols in range(3, max_cols + 1):
        rows = max(3, math.ceil(n / cols))
        r_bound_x = 1.0 / (2 * cols + 1)
        r_bound_y = 1.0 / (math.sqrt(3) * (rows - 1) + 2)
        r = min(r_bound_x, r_bound_y)
        if r > best_r:
            best_r = r
            best_cols = cols
            best_rows = rows

    r = best_r - EPS

    centres: List[Tuple[float, float]] = []
    for row in range(best_rows):
        y = r + row * (math.sqrt(3) * r)
        x_offset = r if row % 2 else 0.0
        for col in range(best_cols):
            x = r + 2 * r * col + x_offset
            if x + r <= 1.0 + EPS and y + r <= 1.0 + EPS:
                centres.append((x, y))

    centres.sort(key=lambda p: abs(p[0] - 0.5) + abs(p[1] - 0.5))
    return centres[:n]


def _hex_seed(n: int) -> List[Tuple[float, float, float]]:
    """
    Hex lattice with uniform radius chosen by pair/boundary limits.
    """
    centres = _hex_centers(n)
    if not centres:
        return []
    min_boundary = min(_min_boundary_margin(x, y) for x, y in centres)
    min_pair = _min_pair_half_distance(centres)
    r_final = max(min(min_boundary, min_pair) - EPS, EPS)
    return [(x, y, r_final) for x, y in centres]


def _candidate_points_grid() -> List[Tuple[float, float]]:
    """Generate a deterministic, centre-biased candidate point list."""
    pts: List[Tuple[float, float]] = []
    # Central and mid-edge anchors.
    anchors = [
        (0.5, 0.5),
        (0.25, 0.5),
        (0.75, 0.5),
        (0.5, 0.25),
        (0.5, 0.75),
    ]
    pts.extend(anchors)

    # Multi-scale grids to enrich options.
    for scale in (5, 6, 7):
        step = 1.0 / (scale + 1)
        for i in range(scale):
            for j in range(scale):
                pts.append(((i + 1) * step, (j + 1) * step))

    # Sort by closeness to centre to keep ordering stable and useful.
    pts = sorted(set(pts), key=lambda p: abs(p[0] - 0.5) + abs(p[1] - 0.5))
    return pts


def _max_feasible_radius(
    x: float, y: float, circles: Sequence[Tuple[float, float, float]]
) -> float:
    limit = _min_boundary_margin(x, y)
    for cx, cy, cr in circles:
        limit = min(limit, _euclidean((x, y), (cx, cy)) - cr)
        if limit <= 0:
            return -1.0
    return limit - EPS


def _inflate_existing(circles: List[Tuple[float, float, float]]) -> None:
    """
    Single pass local inflation: grow each circle toward its current limit
    without violating neighbours. Keeps runtime O(n^2).
    """
    for idx, (x, y, r) in enumerate(circles):
        limit = _max_feasible_radius(x, y, circles[:idx] + circles[idx + 1 :])
        if limit <= r:
            continue
        # Move halfway to limit to stay stable.
        target = r + 0.5 * (limit - r)
        circles[idx] = (x, y, target)


def _greedy_insert_seed(n: int) -> List[Tuple[float, float, float]]:
    """
    Greedy insertion of circles at candidate points, each with maximal safe radius.
    """
    candidates = _candidate_points_grid()
    circles: List[Tuple[float, float, float]] = []

    for _ in range(n):
        best_point: Tuple[float, float] | None = None
        best_radius = -1.0
        for x, y in candidates:
            r = _max_feasible_radius(x, y, circles)
            if r > best_radius:
                best_radius = r
                best_point = (x, y)
        if best_point is None or best_radius <= 0:
            break
        circles.append((best_point[0], best_point[1], best_radius))
        _inflate_existing(circles)

    return circles


def _refine_equal_radius(
    centers: Sequence[Tuple[float, float]], iterations: int = 12
) -> List[Tuple[float, float, float]]:
    """
    Light repulsive refinement: nudge overlapping centres apart, then recompute
    a uniform radius limited by pairwise distances and boundaries.
    """
    centers = list(centers)
    for _ in range(iterations):
        moved = False
        for i in range(len(centers)):
            xi, yi = centers[i]
            fx = fy = 0.0
            for j in range(len(centers)):
                if i == j:
                    continue
                xj, yj = centers[j]
                dx = xi - xj
                dy = yi - yj
                dist_sq = dx * dx + dy * dy
                if dist_sq < 1e-6:
                    continue
                inv = 1.0 / dist_sq
                fx += dx * inv
                fy += dy * inv
            xi += fx * 0.003
            yi += fy * 0.003
            xi = min(max(xi, EPS), 1.0 - EPS)
            yi = min(max(yi, EPS), 1.0 - EPS)
            centers[i] = (xi, yi)
            moved = moved or abs(fx) + abs(fy) > 0
        if not moved:
            break

    min_boundary = min(_min_boundary_margin(x, y) for x, y in centers)
    min_pair = _min_pair_half_distance(centers)
    r = max(min(min_boundary, min_pair) - EPS, EPS)
    return [(x, y, r) for x, y in centers]


def _apply_jitter(
    centers: Sequence[Tuple[float, float]], amplitude: float = 0.0022
) -> List[Tuple[float, float]]:
    """
    Small deterministic jitter to break symmetries while staying inside bounds.
    """
    shaken: List[Tuple[float, float]] = []
    for idx, (x, y) in enumerate(centers):
        jx = math.sin((idx + 1) * 1.61803398875) * amplitude
        jy = math.sin((idx + 1) * 2.2360679775) * amplitude
        nx = min(max(x + jx, EPS), 1.0 - EPS)
        ny = min(max(y + jy, EPS), 1.0 - EPS)
        shaken.append((nx, ny))
    return shaken


def _uniform_radius_from_centers(centers: Sequence[Tuple[float, float]]) -> float:
    if not centers:
        return 0.0
    min_boundary = min(_min_boundary_margin(x, y) for x, y in centers)
    min_pair = _min_pair_half_distance(centers)
    return max(min(min_boundary, min_pair) - 2 * EPS, EPS)


def _deflate_to_valid(
    circles: Sequence[Tuple[float, float, float]], attempts: int = 6
) -> List[Tuple[float, float, float]]:
    current = list(circles)
    for _ in range(attempts):
        if _valid(current):
            return current

        factor = 1.0
        for x, y, r in current:
            margin = _min_boundary_margin(x, y) - EPS
            if margin < r:
                factor = min(factor, max(margin / r, 0.0))

        for i in range(len(current)):
            xi, yi, ri = current[i]
            for j in range(i + 1, len(current)):
                xj, yj, rj = current[j]
                dist = _euclidean((xi, yi), (xj, yj)) - EPS
                limit = (dist) / (ri + rj) if ri + rj > 0 else 1.0
                if limit < 1.0:
                    factor = min(factor, max(limit, 0.0))

        if factor <= 0:
            factor = 0.9

        buffer = 0.998
        current = [(x, y, r * factor * buffer) for x, y, r in current]

    if not _valid(current):
        for _ in range(4):
            if _valid(current):
                break
            current = [(x, y, r * 0.98) for x, y, r in current]
    return current


def _uniform_scale_to_limit(
    circles: Sequence[Tuple[float, float, float]], buffer: float = 0.997
) -> List[Tuple[float, float, float]]:
    if not circles:
        return []

    factor = float("inf")
    for x, y, r in circles:
        if r <= 0:
            return list(circles)
        boundary_limit = (_min_boundary_margin(x, y) - EPS) / r
        factor = min(factor, boundary_limit)

    for i in range(len(circles)):
        xi, yi, ri = circles[i]
        for j in range(i + 1, len(circles)):
            xj, yj, rj = circles[j]
            dist = _euclidean((xi, yi), (xj, yj)) - EPS
            denom = ri + rj
            if denom > 0:
                factor = min(factor, dist / denom)

    if not math.isfinite(factor) or factor <= 1.0:
        return list(circles)

    scale = factor * buffer
    if scale <= 1.0:
        return list(circles)

    return [(x, y, r * scale) for x, y, r in circles]


def _relax_layout(
    centers: Sequence[Tuple[float, float]],
    iterations: int = 26,
) -> List[Tuple[float, float, float]]:
    """
    Deterministic push-and-inflate loop to enlarge radii while resolving overlaps.
    """
    if not centers:
        return []

    positions = _apply_jitter(centers, amplitude=0.0018)
    n = len(positions)
    radii = [_uniform_radius_from_centers(positions)] * n

    for step in range(iterations):
        fx = [0.0] * n
        fy = [0.0] * n

        for i in range(n):
            xi, yi = positions[i]
            ri = radii[i]
            for j in range(i + 1, n):
                xj, yj = positions[j]
                rj = radii[j]
                dx = xi - xj
                dy = yi - yj
                dist = math.hypot(dx, dy) + 1e-9
                target = ri + rj + 2.5 * EPS
                if dist < target:
                    overlap = target - dist
                    scale = overlap / dist
                    fx_i = dx * scale * 0.35
                    fy_i = dy * scale * 0.35
                    fx[i] += fx_i
                    fy[i] += fy_i
                    fx[j] -= fx_i
                    fy[j] -= fy_i

        for i in range(n):
            xi, yi = positions[i]
            ri = radii[i]
            left_gap = (xi - ri) - EPS
            right_gap = (1.0 - (xi + ri)) - EPS
            bottom_gap = (yi - ri) - EPS
            top_gap = (1.0 - (yi + ri)) - EPS
            if left_gap < 0:
                fx[i] += -left_gap * 0.6
            if right_gap < 0:
                fx[i] -= -right_gap * 0.6
            if bottom_gap < 0:
                fy[i] += -bottom_gap * 0.6
            if top_gap < 0:
                fy[i] -= -top_gap * 0.6

        max_step = 0.004 if step < iterations // 2 else 0.0025
        for i in range(n):
            px, py = positions[i]
            move_x = max(-max_step, min(max_step, fx[i]))
            move_y = max(-max_step, min(max_step, fy[i]))
            px = min(max(px + move_x, EPS), 1.0 - EPS)
            py = min(max(py + move_y, EPS), 1.0 - EPS)
            positions[i] = (px, py)

        circles_snapshot = [
            (positions[k][0], positions[k][1], radii[k]) for k in range(n)
        ]
        updated_radii: List[float] = []
        for i in range(n):
            x, y = positions[i]
            limit = _max_feasible_radius(
                x, y, circles_snapshot[:i] + circles_snapshot[i + 1 :]
            )
            current = radii[i]
            if limit > current:
                grown = current + 0.78 * (limit - current)
                updated_radii.append(grown)
            else:
                reduced_target = max(limit, EPS)
                shrunk = current - 0.3 * (current - reduced_target)
                updated_radii.append(max(shrunk, EPS))

        radii = updated_radii

    circles = [(positions[i][0], positions[i][1], radii[i]) for i in range(n)]
    circles = _deflate_to_valid(circles)
    circles = _uniform_scale_to_limit(circles)
    circles = _deflate_to_valid(circles, attempts=2)
    _inflate_existing(circles)
    circles = _deflate_to_valid(circles, attempts=2)
    return circles


def _baseline_diagonal(n: int) -> List[Tuple[float, float, float]]:
    """
    Simple diagonal fallback to guarantee a valid output.
    """
    r = 1.0 / (4.0 * n)
    positions = [i / (n - 1) if n > 1 else 0.0 for i in range(n)]
    step = 1.0 - 2.0 * r
    return [(r + t * step, r + t * step, r) for t in positions]


def pack_circles(n: int = 26) -> Iterable[Tuple[float, float, float]]:
    """
    Construct a deterministic packing of n disjoint circles in the unit square.

    The solver tries multiple lightweight heuristics and returns the valid
    configuration with the largest total radius sum among:
    - A relaxed hex/grid layout with deterministic push-and-inflate.
    - A centre-biased grid with uniform inflation.
    - Greedy insertion with local inflation.
    - A light repulsive refinement of the grid centres.
    """
    if n <= 0:
        raise ValueError("n must be a positive integer.")

    if n == 1:
        return [(0.5, 0.5, 0.5)]

    candidates: List[List[Tuple[float, float, float]]] = []

    hex_centres = _hex_centers(n)
    relaxed_hex = _relax_layout(hex_centres)
    if len(relaxed_hex) == n and _valid(relaxed_hex):
        candidates.append(relaxed_hex)

    grid_seed = _grid_jitter_seed(n)
    relaxed_grid = _relax_layout([(x, y) for x, y, _ in grid_seed])
    if len(relaxed_grid) == n and _valid(relaxed_grid):
        candidates.append(relaxed_grid)

    if _valid(grid_seed):
        candidates.append(grid_seed)

    hex_seed = _hex_seed(n)
    if _valid(hex_seed):
        candidates.append(hex_seed)

    greedy_seed = _greedy_insert_seed(n)
    if len(greedy_seed) == n and _valid(greedy_seed):
        candidates.append(greedy_seed)

    refined = _refine_equal_radius([(x, y) for x, y, _ in grid_seed])
    if _valid(refined):
        candidates.append(refined)

    if not candidates:
        fallback = _baseline_diagonal(n)
        return fallback

    best = max(candidates, key=_sum_radii)
    return best
