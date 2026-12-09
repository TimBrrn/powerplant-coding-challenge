"""The greedy commitment, graded against an exhaustive search."""

import random

import pytest

from powerplant.domain.dispatch import dispatch
from powerplant.domain.errors import InfeasibleLoad
from powerplant.domain.models import PlantType, Power, PowerPlant, Unit
from powerplant.domain.pricing import merit_order
from tests.oracle import best_plan


def unit(name: str, cost: float, pmin: float, pmax: float) -> Unit:
    """A bare unit: only (cost, pmin, pmax) matters here."""
    plant = PowerPlant(
        name, PlantType.GASFIRED, 0.5, Power.from_mw(pmin), Power.from_mw(pmax)
    )
    return Unit(plant, cost, plant.pmin, plant.pmax)


def _random_range(rng) -> tuple[int, int]:
    pmax = rng.randrange(10, 500)
    return rng.randrange(0, pmax + 1), pmax


@pytest.mark.parametrize("load_mw, wind_pct", [(480, 60), (480, 0), (910, 60)])
def test_the_heuristic_is_optimal_on_the_example_payloads(
    plants, fuels, load_mw, wind_pct
):
    units = merit_order(plants, fuels(wind_pct))
    load = Power.from_mw(load_mw)

    assert dispatch(load, units).total_cost == pytest.approx(
        best_plan(load, units).total_cost
    )


def test_the_heuristic_never_beats_the_exhaustive_search():
    """Fuzz: any plan we return must cost at least the optimum."""
    rng = random.Random(20251209)

    for _ in range(100):
        fleet = [
            unit(f"u{i}", rng.uniform(1, 200), *_random_range(rng))
            for i in range(rng.randrange(2, 8))
        ]
        load = Power.from_mw(rng.randrange(0, 1500))
        try:
            plan = dispatch(load, fleet)
        except InfeasibleLoad:
            continue

        optimum = best_plan(load, fleet)
        assert optimum is not None
        assert plan.total_cost >= optimum.total_cost - 1e-9


@pytest.mark.xfail(
    strict=True,
    reason="known limitation: the greedy commitment never un-commits a unit",
)
def test_greedy_gives_up_where_an_exhaustive_search_succeeds():
    """Committing the cheap 10-15 MW unit blocks the 30 MW unit that alone fits."""
    fleet = [unit("cheap", 1, 10, 15), unit("must_run", 2, 30, 30)]
    load = Power.from_mw(30)

    assert best_plan(load, fleet) is not None
    dispatch(load, fleet)


@pytest.mark.xfail(
    strict=True,
    reason="known limitation: free wind is committed before a cheaper overall set is weighed",
)
def test_greedy_can_pick_a_costlier_commitment(plants, fuels):
    """Serving 50 MW with windpark2 + turbojet costs more than
    gasfiredsomewhatsmaller alone."""
    units = merit_order(plants, fuels(100))
    load = Power.from_mw(50)

    assert dispatch(load, units).total_cost == pytest.approx(
        best_plan(load, units).total_cost
    )