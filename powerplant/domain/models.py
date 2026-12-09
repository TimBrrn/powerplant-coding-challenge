"""Domain model for the unit-commitment problem.

Vocabulary: load, merit order, unit commitment, dispatch, curtailment.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

from .errors import (
    BalanceViolation,
    CommitmentViolation,
    InvalidFuels,
    InvalidPowerPlant,
    InvariantViolation,
)


@dataclass(frozen=True, order=True)
class Power:
    """A power value, stored as an integer number of 0.1 MW steps.

    The challenge requires every value to be a multiple of 0.1 MW and the total
    to match the load exactly. Integers guarantee both; floats guarantee neither.
    """

    deci_mw: int

    def __post_init__(self) -> None:
        if self.deci_mw < 0:
            raise InvariantViolation(
                f"power cannot be negative: {self.deci_mw / 10} MW"
            )

    @classmethod
    def from_mw(cls, mw: float) -> Power:
        """Snap a MW value onto the 0.1 MW grid, rounding half up.

        Also absorbs float noise: 36 * 0.6 == 21.599999999999998.
        """
        return cls(math.floor(mw * 10 + 0.5))

    @property
    def mw(self) -> float:
        return self.deci_mw / 10

    def __add__(self, other: Power) -> Power:
        if not isinstance(other, Power):
            return NotImplemented
        return Power(self.deci_mw + other.deci_mw)

    def __sub__(self, other: Power) -> Power:
        if not isinstance(other, Power):
            return NotImplemented
        return Power(self.deci_mw - other.deci_mw)

    def __bool__(self) -> bool:
        """Producing zero power means the unit is off."""
        return self.deci_mw != 0

    def __str__(self) -> str:
        return f"{self.mw:.1f} MW"


ZERO = Power(0)


class PlantType(StrEnum):
    GASFIRED = "gasfired"
    TURBOJET = "turbojet"
    WINDTURBINE = "windturbine"


@dataclass(frozen=True)
class PowerPlant:
    """A powerplant as described by the caller, before any market data."""

    name: str
    type: PlantType
    efficiency: float
    pmin: Power
    pmax: Power

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidPowerPlant("powerplant name is required")
        if not 0 < self.efficiency <= 1:
            raise InvalidPowerPlant(
                f"{self.name}: efficiency must be in ]0, 1], got {self.efficiency}"
            )
        if self.pmin > self.pmax:
            raise InvalidPowerPlant(
                f"{self.name}: pmin ({self.pmin}) exceeds pmax ({self.pmax})"
            )


@dataclass(frozen=True)
class Fuels:
    """Market data for the hour being planned."""

    gas_price: float       # euro/MWh
    kerosine_price: float  # euro/MWh
    co2_price: float       # euro/ton
    wind_pct: float        # 0..100

    def __post_init__(self) -> None:
        if min(self.gas_price, self.kerosine_price, self.co2_price) < 0:
            raise InvalidFuels("fuel prices cannot be negative")
        if not 0 <= self.wind_pct <= 100:
            raise InvalidFuels(f"wind must be in [0, 100] %, got {self.wind_pct}")


@dataclass(frozen=True)
class Unit:
    """A powerplant priced and derated against the current market data.

    The dispatcher sees only (marginal_cost, pmin, pmax), never a fuel. A
    windturbine is a unit with pmin == pmax -- on at its available power, or
    off -- so the dispatcher needs no special case for wind.
    """

    plant: PowerPlant
    marginal_cost: float  # euro/MWh
    pmin: Power
    pmax: Power

    @property
    def name(self) -> str:
        return self.plant.name


@dataclass(frozen=True)
class Allocation:
    """How much one unit produces: either off, or within [pmin, pmax]."""

    unit: Unit
    power: Power

    def __post_init__(self) -> None:
        if self.power and not (self.unit.pmin <= self.power <= self.unit.pmax):
            raise CommitmentViolation(
                f"{self.unit.name}: {self.power} is outside "
                f"[{self.unit.pmin}, {self.unit.pmax}]"
            )


@dataclass(frozen=True)
class ProductionPlan:
    """The answer. Total production must equal the load."""

    load: Power
    allocations: tuple[Allocation, ...]

    def __post_init__(self) -> None:
        produced = sum((a.power for a in self.allocations), ZERO)
        if produced != self.load:
            raise BalanceViolation(
                f"production {produced} does not match load {self.load}"
            )

    @property
    def total_cost(self) -> float:
        """Euro for the hour. Used for logging and by the oracle tests."""
        return sum(a.power.mw * a.unit.marginal_cost for a in self.allocations)