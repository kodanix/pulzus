"""Pure incident state machine, kept free of I/O so it is unit-testable."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    status: str               # new monitor status: up / down / unchanged value
    consecutive_failures: int
    open_incident: bool       # open a new incident now
    resolve_incident: bool    # resolve the open incident now


def decide(ok: bool, status: str, consecutive_failures: int, threshold: int) -> Decision:
    if ok:
        return Decision("up", 0, open_incident=False, resolve_incident=(status == "down"))
    failures = consecutive_failures + 1
    if status != "down" and failures >= threshold:
        return Decision("down", failures, open_incident=True, resolve_incident=False)
    return Decision(status, failures, open_incident=False, resolve_incident=False)
