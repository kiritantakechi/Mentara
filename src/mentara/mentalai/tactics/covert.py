"""Teams that walk into buildings: engineers, garrisons and spies."""

from mentara.mentalai.tactics._script import (
    AGENT_TIMEOUT,
    MOP_UP,
    REGROUP,
    SPY_SKIP_PERCENT,
    STAGE_TIMEOUT,
    TAKE_VEHICLES,
    Action,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    gather,
    strike,
    timed,
    tries,
)

__all__ = [
    "battle_bunker_garrison",
    "bio_reactor_garrison",
    "bridge_repair",
    "building_infiltration",
    "civilian_garrison",
    "tank_bunker_garrison",
    "tech_capture",
    "vehicle_hijack",
]


def tech_capture() -> Script:
    """Engineers capturing neutral tech under a retry clock."""
    lines = tries(*timed(AGENT_TIMEOUT, strike(Target.TECH, once=True)))
    return Script(ScriptCode.TECH_CAPTURE, "Capture", lines)


def bridge_repair() -> Script:
    """Engineer mending broken bridge huts (`37`) under a clock."""
    lines = tries(*timed(AGENT_TIMEOUT, strike(Target.BROKEN_BRIDGE_HUT, once=True)))
    return Script(ScriptCode.BRIDGE_REPAIR, "Bridge Repair", lines)


def civilian_garrison() -> Script:
    """Infantry occupying the nearest civilian structure (`64,0`)."""
    lines = ((Action.GARRISON, 0), attack(Quarry.VEHICLES), *MOP_UP)
    return Script(ScriptCode.CIVILIAN_GARRISON, "Garrison", lines)


def battle_bunker_garrison() -> Script:
    """Infantry manning the house's Battle Bunker (`63,0`)."""
    return Script(
        ScriptCode.BATTLE_BUNKER_GARRISON,
        "Battle Bunker",
        ((Action.OCCUPY_BATTLE_BUNKER, 0),),
    )


def tank_bunker_garrison() -> Script:
    """Vanguard vehicles manning the house's Tank Bunker (`61,0`)."""
    return Script(
        ScriptCode.TANK_BUNKER_GARRISON, "Tank Bunker", ((Action.ENTER_TANK_BUNKER, 0),)
    )


def bio_reactor_garrison() -> Script:
    """Infantry powering the house's Bio Reactor (`62,0`)."""
    return Script(
        ScriptCode.BIO_REACTOR_GARRISON, "Bio Reactor", ((Action.ENTER_BIO_REACTOR, 0),)
    )


def vehicle_hijack() -> Script:
    """Vehicle thieves seizing enemy armour (`67,0`)."""
    lines = (REGROUP, *timed(STAGE_TIMEOUT, gather()), TAKE_VEHICLES)
    return Script(ScriptCode.VEHICLE_HIJACK, "Hijack", lines)


def building_infiltration(target: Target, label: str) -> Script:
    """Spy infiltrating the nearest enemy building of `target`."""
    wait = (Action.SKIP_CHANCE, SPY_SKIP_PERCENT)
    lines = tries(*timed(AGENT_TIMEOUT, wait, strike(target, once=True)))
    return Script(
        ScriptCode.BUILDING_INFILTRATION_BASE + target, f"Spy vs {label}", lines
    )
