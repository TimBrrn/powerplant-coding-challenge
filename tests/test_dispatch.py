"""Unit commitment and economic dispatch."""

import pytest

from powerplant.domain.dispatch import dispatch
from powerplant.domain.errors import InfeasibleLoad
from powerplant.domain.models import ZERO, Power
from powerplant.domain.pricing import merit_order


@pytest.fixture
def plan(plants, fuels):
    """Build a production plan for the six example plants."""

    def make(load_mw: float, wind_pct: float):
        return dispatch(Power.from_mw(load_mw), merit_order(plants, fuels(wind_pct)))

    return make


def powers(production_plan) -> dict[str, float]:
    """Produced power per plant name, in MW."""
    return {a.unit.name: a.power.mw for a in production_plan.allocations}


def total(production_plan) -> Power:
    return sum((a.power for a in production_plan.allocations), ZERO)


def test_payload3_matches_the_published_expected_response(plan):
    assert powers(plan(910, wind_pct=60)) == {
        "windpark1": 90.0,
        "windpark2": 21.6,
        "gasfiredbig1": 460.0,
        "gasfiredbig2": 338.4,
        "gasfiredsomewhatsmaller": 0.0,
        "tj1": 0.0,
    }


def test_payload1_serves_the_load_with_free_wind_and_one_gas_plant(plan):
    assert powers(plan(480, wind_pct=60)) == {
        "windpark1": 90.0,
        "windpark2": 21.6,
        "gasfiredbig1": 368.4,
        "gasfiredbig2": 0.0,
        "gasfiredsomewhatsmaller": 0.0,
        "tj1": 0.0,
    }


def test_payload2_backs_a_plant_down_so_another_can_honour_its_pmin(plan):
    """Without wind, running gasfiredbig1 flat out leaves 20 MW to cover, which
    is below gasfiredbig2's pmin of 100 MW. Both have the same marginal cost,
    so the plan backs the first down to 380 MW and starts the second at pmin.
    """
    assert powers(plan(480, wind_pct=0)) == {
        "windpark1": 0.0,
        "windpark2": 0.0,
        "gasfiredbig1": 380.0,
        "gasfiredbig2": 100.0,
        "gasfiredsomewhatsmaller": 0.0,
        "tj1": 0.0,
    }


def test_a_zero_load_switches_everything_off(plan):
    assert all(a.power == ZERO for a in plan(0, wind_pct=60).allocations)


def test_wind_stays_off_when_it_would_overshoot_the_load(plan):
    """At full wind windpark1 alone would deliver 150 MW. For a 50 MW load it
    has to stay off, free power or not: it is all-or-nothing.
    """
    result = plan(50, wind_pct=100)

    assert powers(result)["windpark1"] == 0.0
    assert total(result) == Power.from_mw(50)


def test_rounding_to_the_grid_does_not_drift_the_total(plan):
    """37% of windpark2's 36 MW is 13.32 MW. Snapping it to 13.3 must not leave
    the total short of the load.
    """
    result = plan(300, wind_pct=37)

    assert powers(result)["windpark2"] == 13.3
    assert total(result) == Power.from_mw(300)


def test_a_load_above_total_capacity_is_rejected(plan):
    with pytest.raises(InfeasibleLoad):
        plan(10_000, wind_pct=60)


def test_a_load_below_every_pmin_is_rejected(plants, fuels):
    """Only the two big gas plants are available; neither runs below 100 MW."""
    big_only = [p for p in plants if p.name.startswith("gasfiredbig")]

    with pytest.raises(InfeasibleLoad):
        dispatch(Power.from_mw(50), merit_order(big_only, fuels(0)))