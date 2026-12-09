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


def test_random_fleets_never_crash_the_dispatcher():
    """Fuzz: dispatch either returns a plan or declines with InfeasibleLoad.

    Anything else escaping -- a violated invariant, a division by zero -- is a
    bug, and fails this test.
    """
    rng = random.Random(20251209)

    for _ in range(100):
        fleet = [
            unit(f"u{i}", rng.uniform(1, 200), *_random_range(rng))
            for i in range(rng.randrange(2, 8))
        ]
        try:
            dispatch(Power.from_mw(rng.randrange(0, 1500)), fleet)
        except InfeasibleLoad:
            pass


def test_greedy_gives_up_although_a_plan_exists():
    """Known limitation: committing the cheap unit spends the pmin budget and
    blocks the only unit that fits. An exhaustive search finds the plan.
    """
    fleet = [unit("cheap", 1, 10, 15), unit("must_run", 2, 30, 30)]
    load = Power.from_mw(30)

    assert best_plan(load, fleet) is not None

    with pytest.raises(InfeasibleLoad):
        dispatch(load, fleet)


def test_greedy_picks_a_costlier_commitment_at_full_wind(plants, fuels):
    """Known limitation: 50 MW served by windpark2 (free) plus the turbojet,
    where gasfiredsomewhatsmaller alone would be 12% cheaper.
    """
    units = merit_order(plants, fuels(100))
    load = Power.from_mw(50)

    greedy = dispatch(load, units).total_cost
    optimum = best_plan(load, units).total_cost

    assert greedy > optimum
    assert greedy / optimum == pytest.approx(1.12, abs=0.01)
