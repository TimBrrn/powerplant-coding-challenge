"""The domain's front door: one call from a request to a production plan."""

from __future__ import annotations

from collections.abc import Sequence

from .dispatch import dispatch
from .models import Fuels, Power, PowerPlant, ProductionPlan
from .pricing import merit_order


def plan_production(
    load: Power, plants: Sequence[PowerPlant], fuels: Fuels
) -> ProductionPlan:
    """Price the plants against the market, then decide who produces what."""
    return dispatch(load, merit_order(plants, fuels))