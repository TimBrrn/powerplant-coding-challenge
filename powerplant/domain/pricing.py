"""Merit order: turn powerplants plus market data into priced, ranked units."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from .models import Fuels, PlantType, Power, PowerPlant, Unit

# Emissions attributed to one MWh of electricity, per the challenge statement.
CO2_TONS_PER_MWH = 0.3


def _gasfired(plant: PowerPlant, fuels: Fuels) -> Unit:
    cost = fuels.gas_price / plant.efficiency + CO2_TONS_PER_MWH * fuels.co2_price
    return Unit(plant, cost, plant.pmin, plant.pmax)


def _turbojet(plant: PowerPlant, fuels: Fuels) -> Unit:
    cost = fuels.kerosine_price / plant.efficiency
    return Unit(plant, cost, plant.pmin, plant.pmax)


def _windturbine(plant: PowerPlant, fuels: Fuels) -> Unit:
    """Wind is free but not adjustable: available power is both pmin and pmax."""
    available = Power.from_mw(plant.pmax.mw * fuels.wind_pct / 100)
    return Unit(plant, 0.0, available, available)


_PRICERS: dict[PlantType, Callable[[PowerPlant, Fuels], Unit]] = {
    PlantType.GASFIRED: _gasfired,
    PlantType.TURBOJET: _turbojet,
    PlantType.WINDTURBINE: _windturbine,
}

# A registry is only as good as its completeness: fail at import, not in prod.
assert _PRICERS.keys() == set(PlantType)


def merit_order(plants: Iterable[PowerPlant], fuels: Fuels) -> list[Unit]:
    """Price and derate every plant, cheapest first."""
    units = [_PRICERS[plant.type](plant, fuels) for plant in plants]
    return sorted(units, key=lambda unit: unit.marginal_cost)