"""Merit order: pricing and derating plants against market data."""

import pytest

from powerplant.domain.models import ZERO, PlantType, Power
from powerplant.domain.pricing import CO2_TONS_PER_MWH, merit_order


@pytest.fixture
def units(plants, fuels):
    """The example plants priced at 60% wind, keyed by name."""
    return {u.name: u for u in merit_order(plants, fuels(60))}


def test_orders_units_from_cheapest_to_most_expensive(plants, fuels):
    ordered = merit_order(plants, fuels(60))

    assert [u.name for u in ordered] == [
        "windpark1",
        "windpark2",
        "gasfiredbig1",
        "gasfiredbig2",
        "gasfiredsomewhatsmaller",
        "tj1",
    ]


def test_wind_is_free(units):
    assert units["windpark1"].marginal_cost == 0


def test_gas_cost_includes_co2_allowances(units):
    assert units["gasfiredbig1"].marginal_cost == pytest.approx(
        13.4 / 0.53 + CO2_TONS_PER_MWH * 20
    )


def test_turbojet_is_not_charged_for_co2(units):
    """Assumption: the challenge only attributes emissions to gas-fired plants."""
    assert units["tj1"].marginal_cost == pytest.approx(50.8 / 0.3)


def test_wind_is_derated_by_the_wind_percentage(units):
    assert units["windpark1"].pmax == Power.from_mw(90)
    assert units["windpark2"].pmax == Power.from_mw(21.6)


def test_wind_is_all_or_nothing(units):
    """A windturbine runs at its available power or not at all: pmin == pmax."""
    windturbines = [
        u for u in units.values() if u.plant.type is PlantType.WINDTURBINE
    ]

    assert windturbines
    assert all(u.pmin == u.pmax for u in windturbines)


def test_no_wind_leaves_windturbines_with_nothing_to_offer(plants, fuels):
    becalmed = {u.name: u for u in merit_order(plants, fuels(0))}

    assert becalmed["windpark1"].pmax == ZERO


def test_thermal_plants_keep_their_declared_range(units):
    assert units["gasfiredbig1"].pmin == Power.from_mw(100)
    assert units["gasfiredbig1"].pmax == Power.from_mw(460)