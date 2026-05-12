# circle-packing campaign for Loreley

## Goal
Optimize `solution.py`'s `pack_circles(n=26)` to return deterministic, non-overlapping circles inside the unit square, maximize `sum_radii`, and keep default `pack_circles()` equivalent to `pack_circles(26)`.

## Primary metric
name: sum_radii
direction: higher_is_better
unit: radius_sum

## Correctness gates
- Positive radii.
- Finite numeric triples `(x, y, r)`.
- Exactly `n` circles for the requested `n`.
- In-bounds inside the unit square.
- No overlap.
- Deterministic output for repeated calls with the same `n`.
- p50 runtime for `pack_circles(26)` no greater than 250 ms.
- `python scripts/local_eval.py --repo-root . --runs 5 --target-n 26 --json`

## Editable scope
- `solution.py`

## Protected scope
- `README.md`
- `pyproject.toml`
- `scripts/**`
- `.gitignore`
- `loreley.program.md`

## Evaluation budget
- 5 repeated runs.
- Target `n=26`.
- p50 <= 250 ms.
- No network.
- No filesystem side effects.
- No unbounded search.

## Complexity policy
- Prefer deterministic constructions or bounded local optimization.
- No new runtime dependencies.
- Prefer small maintainable diffs when metric deltas are close.

## Failure policy
- Invalid geometry, nondeterminism, timeout, interface changes, dependency changes, or protected-scope edits are failures.

## Logging policy
- Result summaries must include `sum_radii`, packing density, circle count, runtime p50, and determinism.
