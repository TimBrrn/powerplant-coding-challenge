"""Domain error taxonomy.

There are exactly two kinds of failure here:

    ClientError         the caller asked for something impossible   -> HTTP 422
    InvariantViolation  we computed something we promised not to    -> HTTP 500

The API layer maps each branch to one status code and never inspects the
message. New domain errors only have to pick the right parent.
"""


class DomainError(Exception):
    """Base class for every error raised by the domain layer."""


class ClientError(DomainError):
    """The caller asked for something the domain refuses. Caller's fault."""


class InfeasibleLoad(ClientError):
    """No combination of the available units can match the requested load."""


class InvalidPowerPlant(ClientError):
    """A powerplant description breaks a domain rule (pmin > pmax)."""


class InvalidFuels(ClientError):
    """Market data breaks a domain rule (negative price, wind outside 0-100%)."""


class InvariantViolation(DomainError):
    """We broke one of our own guarantees. Never the caller's fault: a bug."""


class CommitmentViolation(InvariantViolation):
    """A committed unit is dispatched outside its [pmin, pmax] range."""


class BalanceViolation(InvariantViolation):
    """Total production does not exactly match the load."""