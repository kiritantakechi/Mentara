"""Everything a transport sets down in the enemy's base."""

from typing import Final
lazy from collections.abc import Mapping

from mentara.mentalai.tactics._script import (
    AGENT_TIMEOUT,
    ARRIVAL_FIGHT,
    BREAK_IN,
    DROP_DISTANCE,
    LOAD,
    MOP_UP,
    NEAREST,
    RAID_PROOF,
    REGROUP,
    SAIL_TIMEOUT,
    STAGE_TIMEOUT,
    STRIKE_WINDOW,
    SUCCESS,
    UNLOAD,
    Action,
    Draft,
    Lines,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    cast_groups,
    guard,
    proven,
    rearm,
    strike,
    timed,
    wreck_building,
)

__all__ = [
    "hero_drop",
    "sea_landing",
    "temporal_strike",
    "transport_drop",
    "transport_rush",
    "tunnel_rush",
]


_QUARRY_AT: Final[Mapping[Target, Quarry]] = frozendict(
    {
        Target.POWER: Quarry.POWER,
        Target.FACTORIES: Quarry.FACTORIES,
        Target.CONSTRUCTION_YARD: Quarry.FACTORIES,
        Target.TECH_LAB: Quarry.STRUCTURES,
        Target.SUPERWEAPON: Quarry.STRUCTURES,
    }
)


def _ride_to(target: Target, *, timeout: int = AGENT_TIMEOUT) -> Lines:
    return (
        LOAD,
        (Action.MOVE_DISTANCE, DROP_DISTANCE),
        *timed(timeout, (Action.MOVE_TO_ENEMY, target)),
        UNLOAD,
    )


def transport_drop(target: Target, label: str) -> Script:
    """Deliver engineers beside `target` and capture it."""
    lines = (*_ride_to(target), SUCCESS, strike(target, once=True))
    return Script(ScriptCode.TRANSPORT_DROP_BASE + target, f"Drop vs {label}", lines)


def transport_rush(target: Target, label: str) -> Script:
    """Deliver stormers or saboteurs beside `target` to wreck it."""
    lines = (
        *_ride_to(target),
        *proven(RAID_PROOF, attack(_QUARRY_AT[target])),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )
    return Script(ScriptCode.TRANSPORT_RUSH_BASE + target, f"Rush vs {label}", lines)


def tunnel_rush(target: Target, label: str) -> Script:
    """Drill delivering stormers or saboteurs underground."""
    lines = (
        *_ride_to(target, timeout=SAIL_TIMEOUT),
        *proven(RAID_PROOF, attack(_QUARRY_AT[target])),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )
    return Script(
        ScriptCode.TUNNEL_RUSH_BASE + target,
        f"Tunnel Strike vs {label}",
        lines,
    )


def sea_landing(target: Target, label: str, casts: tuple[int, ...]) -> Script:
    """Hover transport landing a combined-arms party behind base."""
    lines = (
        LOAD,
        (Action.MOVE_DISTANCE, DROP_DISTANCE),
        *timed(SAIL_TIMEOUT, (Action.MOVE_TO_FAR_ENEMY, target)),
        UNLOAD,
        *cast_groups(casts),
        *proven(BREAK_IN, attack(_QUARRY_AT[target])),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )
    return Script(
        ScriptCode.SEA_LANDING_BASE + target,
        f"Landing vs {label}",
        lines,
    )


def hero_drop(building: str, index: int) -> Script:
    """Transport setting a wrecker hero beside an enemy superweapon."""
    lines = (
        LOAD,
        *timed(AGENT_TIMEOUT, (Action.MOVE_TO_BUILDING, NEAREST | index)),
        UNLOAD,
        *wreck_building(index),
    )
    return Script(
        ScriptCode.HERO_DROP_BASE + index,
        f"Hero Drop vs {building}",
        lines,
    )


def temporal_strike(casts: tuple[int, ...]) -> Script:
    """Blink teleporters or temporal erasers onto priority tech."""
    lines = (
        Draft()
        .then(REGROUP, *rearm())
        .either(
            50,
            timed(STAGE_TIMEOUT, (Action.MOVE_TO_ENEMY, Target.TECH_LAB)),
            timed(STAGE_TIMEOUT, (Action.MOVE_TO_ENEMY, Target.SUPERWEAPON)),
        )
        .then(
            guard(ARRIVAL_FIGHT),
            *cast_groups(casts),
            *timed(STRIKE_WINDOW, attack(Quarry.VEHICLES)),
            *proven(BREAK_IN, attack(Quarry.DEFENSES)),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.TEMPORAL_STRIKE, "Temporal Strike", lines)
