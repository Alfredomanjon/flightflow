"""Live data for the web apps, read through the collector's shared receiver cache."""

from typing import Any

from fastapi import APIRouter, HTTPException

from ..aircraft_db import get_aircraft_db
from ..receiver import ReceiverError, get_receiver

router = APIRouter(prefix="/live")


def _enrich_aircraft(data: dict[str, Any]) -> dict[str, Any]:
    db = get_aircraft_db()
    if not db.enabled:
        return data
    aircraft = data.get("aircraft")
    if not isinstance(aircraft, list):
        return data

    enriched = []
    changed = False
    for ac in aircraft:
        if not isinstance(ac, dict) or (ac.get("r") and ac.get("t")):
            enriched.append(ac)
            continue
        reg, ac_type = db.lookup(ac.get("hex"))
        updates: dict[str, Any] = {}
        if not ac.get("r") and reg:
            updates["r"] = reg
        if not ac.get("t") and ac_type:
            updates["t"] = ac_type
        if updates:
            enriched.append({**ac, **updates})
            changed = True
        else:
            enriched.append(ac)

    return {**data, "aircraft": enriched} if changed else data


@router.get("/aircraft")
def live_aircraft():
    try:
        return _enrich_aircraft(get_receiver().aircraft())
    except ReceiverError as e:
        raise HTTPException(status_code=502, detail=f"Receiver unavailable: {e}") from e


@router.get("/stats")
def live_stats():
    try:
        return get_receiver().stats()
    except ReceiverError as e:
        raise HTTPException(status_code=502, detail=f"Receiver stats unavailable: {e}") from e
