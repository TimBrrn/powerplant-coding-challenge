"""HTTP layer: one endpoint, domain errors mapped to status codes, access logs."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from powerplant.api.schemas import AllocationOut, ProductionPlanRequest, to_response
from powerplant.domain.errors import ClientError, InvariantViolation
from powerplant.domain.models import Power
from powerplant.domain.planning import plan_production

# uvicorn imports this module directly, so it owns the logging setup.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s | %(message)s",
)
logger = logging.getLogger("powerplant")

app = FastAPI(
    title="powerplant-coding-challenge",
    description="Computes which powerplants should produce how much to meet a load.",
    version="1.0.0",
)


@app.post("/productionplan")
def production_plan(request: ProductionPlanRequest) -> list[AllocationOut]:
    """Compute how much power each powerplant must produce to meet the load."""
    plan = plan_production(
        Power.from_mw(request.load),
        [plant.to_domain() for plant in request.powerplants],
        request.fuels.to_domain(),
    )
    logger.info(
        "plan for %.1f MW: %.2f EUR, running %s",
        request.load,
        plan.total_cost,
        [a.unit.name for a in plan.allocations if a.power] or ["nothing"],
    )
    return to_response(plan)


@app.exception_handler(ClientError)
def on_client_error(request: Request, exc: ClientError) -> JSONResponse:
    """The payload describes something we cannot honour."""
    logger.warning("rejected: %s", exc)
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(InvariantViolation)
def on_invariant_violation(request: Request, exc: InvariantViolation) -> JSONResponse:
    """We computed a plan that breaks our own rules. Never show it to anyone."""
    logger.error("invalid plan discarded: %s", exc, exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "internal error"})


@app.exception_handler(Exception)
def on_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled error")
    return JSONResponse(status_code=500, content={"detail": "internal error"})


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """One access log line per request, with a correlation id echoed back."""
    request_id = uuid.uuid4().hex[:8]
    started = time.perf_counter()

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id
    logger.info(
        "%s %s -> %s in %.1f ms [%s]",
        request.method,
        request.url.path,
        response.status_code,
        (time.perf_counter() - started) * 1000,
        request_id,
    )
    return response