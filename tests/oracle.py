"""Brute-force unit commitment, used only to grade the heuristic.

Reuses the production economic dispatch, so only the choice of committed set
differs. Exponential: a yardstick, not a product.
"""

from __future__ import annotations

from collections.abc import Sequence

from powerplant.domain.dispatch import economic_dispatch
from powerplant.domain.models import ZERO, Allocation, Power, ProductionPlan, Unit


def best_plan(load: Power, units: Sequence[Unit]) -> ProductionPlan | None:
    """The cheapest plan over all 2**n commitment sets, or None if none works."""
    ranked = sorted(units, key=lambda unit: unit.marginal_cost)
    best: ProductionPlan | None = None

    for mask in range(1 << len(ranked)):
        committed = [i for i in range(len(ranked)) if mask >> i & 1]
        if not _can_serve(load, ranked, committed):
            continue

        powers = economic_dispatch(load, ranked, committed)
        plan = ProductionPlan(
            load=load,
            allocations=tuple(
                Allocation(unit, powers.get(index, ZERO))
                for index, unit in enumerate(ranked)
            ),
        )
        if best is None or plan.total_cost < best.total_cost:
            best = plan

    return best


def _can_serve(load: Power, ranked: Sequence[Unit], committed: Sequence[int]) -> bool:
    floor = sum((ranked[i].pmin for i in committed), ZERO)
    ceiling = sum((ranked[i].pmax for i in committed), ZERO)
    return floor <= load <= ceiling