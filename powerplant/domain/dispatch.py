"""Unit commitment and economic dispatch.

    commitment  which units run        -- combinatorial, the hard part
    dispatch    how much each produces -- trivial once the set is fixed
"""

from __future__ import annotations

from collections.abc import Sequence

from .errors import InfeasibleLoad
from .models import ZERO, Allocation, Power, ProductionPlan, Unit


def dispatch(load: Power, units: Sequence[Unit]) -> ProductionPlan:
    """Decide how much each unit produces so that the total equals the load.

    Units are ranked here rather than assumed ranked: correctness depends on it.
    """
    ranked = sorted(units, key=lambda unit: unit.marginal_cost)
    committed = _commit(load, ranked)
    powers = economic_dispatch(load, ranked, committed)

    return ProductionPlan(
        load=load,
        allocations=tuple(
            Allocation(unit, powers.get(index, ZERO))
            for index, unit in enumerate(ranked)
        ),
    )


def _commit(load: Power, ranked: Sequence[Unit]) -> list[int]:
    """Pick which units to switch on, walking the merit order.

    A unit joins the set only if its pmin still fits under the load. Returns
    their indices in `ranked`, cheapest first.
    """
    committed: list[int] = []
    floor = ZERO    # what the set must produce, even at minimum
    ceiling = ZERO  # what the set can produce, flat out

    for index, unit in enumerate(ranked):
        if ceiling >= load:
            break  # cheaper units already cover it; anything else costs more
        if floor + unit.pmin <= load:
            committed.append(index)
            floor += unit.pmin
            ceiling += unit.pmax

    if ceiling < load:
        raise InfeasibleLoad(
            f"cannot match a load of {load}: the units that can run without "
            f"overshooting it total {ceiling}"
        )
    return committed


def economic_dispatch(
    load: Power, ranked: Sequence[Unit], committed: Sequence[int]
) -> dict[int, Power]:
    """Spread the load over an already-chosen set, cheapest unit first.

    Every committed unit runs at its pmin; the rest goes to the cheapest units
    until they are flat out. Optimal for a given set.
    """
    powers = {index: ranked[index].pmin for index in committed}
    surplus = load - sum(powers.values(), ZERO)

    for index in committed:
        if not surplus:
            break
        room = min(surplus, ranked[index].pmax - powers[index])
        powers[index] += room
        surplus -= room

    return powers