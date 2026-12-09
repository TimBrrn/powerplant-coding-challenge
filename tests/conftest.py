"""Shared test fixtures.

Domain tests build objects by hand; the raw JSON files are for the API tests.
"""

import json
from pathlib import Path

import pytest

from powerplant.domain.models import Fuels, PlantType, Power, PowerPlant

EXAMPLES = Path(__file__).resolve().parent.parent / "example_payloads"


@pytest.fixture
def example_payload():
    """Load one of the JSON files shipped with the challenge."""

    def load(name: str) -> dict:
        return json.loads((EXAMPLES / f"{name}.json").read_text())

    return load


@pytest.fixture
def plants() -> list[PowerPlant]:
    """The six powerplants shared by all three example payloads."""
    mw = Power.from_mw
    return [
        PowerPlant("gasfiredbig1", PlantType.GASFIRED, 0.53, mw(100), mw(460)),
        PowerPlant("gasfiredbig2", PlantType.GASFIRED, 0.53, mw(100), mw(460)),
        PowerPlant("gasfiredsomewhatsmaller", PlantType.GASFIRED, 0.37, mw(40), mw(210)),
        PowerPlant("tj1", PlantType.TURBOJET, 0.30, mw(0), mw(16)),
        PowerPlant("windpark1", PlantType.WINDTURBINE, 1, mw(0), mw(150)),
        PowerPlant("windpark2", PlantType.WINDTURBINE, 1, mw(0), mw(36)),
    ]


@pytest.fixture
def fuels():
    """Example market data; only the wind percentage varies between payloads."""

    def make(wind_pct: float) -> Fuels:
        return Fuels(
            gas_price=13.4,
            kerosine_price=50.8,
            co2_price=20,
            wind_pct=wind_pct,
        )

    return make