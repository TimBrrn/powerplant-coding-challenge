"""The HTTP contract, and its translation to the domain.

An anti-corruption layer: `"gas(euro/MWh)"` is Engie's wire format, not a
domain concept. Nothing downstream should ever see that key.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from powerplant.domain.models import (
    Fuels,
    PlantType,
    Power,
    PowerPlant,
    ProductionPlan,
)

# Huge loads overflow the conversion to tenths of a MW. Reject them here.
MAX_MW = 1e9


class FuelsIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    gas: float = Field(alias="gas(euro/MWh)", ge=0)
    kerosine: float = Field(alias="kerosine(euro/MWh)", ge=0)
    co2: float = Field(alias="co2(euro/ton)", ge=0)
    wind: float = Field(alias="wind(%)", ge=0, le=100)

    def to_domain(self) -> Fuels:
        return Fuels(self.gas, self.kerosine, self.co2, self.wind)


class PowerPlantIn(BaseModel):
    name: str = Field(min_length=1)
    type: PlantType
    efficiency: float = Field(gt=0, le=1)
    pmin: float = Field(ge=0, le=MAX_MW)
    pmax: float = Field(ge=0, le=MAX_MW)

    def to_domain(self) -> PowerPlant:
        return PowerPlant(
            name=self.name,
            type=self.type,
            efficiency=self.efficiency,
            pmin=Power.from_mw(self.pmin),
            pmax=Power.from_mw(self.pmax),
        )


class ProductionPlanRequest(BaseModel):
    load: float = Field(ge=0, le=MAX_MW)
    fuels: FuelsIn
    powerplants: list[PowerPlantIn] = Field(min_length=1)


class AllocationOut(BaseModel):
    name: str
    p: float


def to_response(plan: ProductionPlan) -> list[AllocationOut]:
    """Serialise a plan into the flat array the challenge asks for."""
    return [AllocationOut(name=a.unit.name, p=a.power.mw) for a in plan.allocations]