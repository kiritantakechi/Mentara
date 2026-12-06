"""Fleets at sea, and the hulls that cross water to raid."""

from mentara.mentalai.tactics._script import (
    ALL_MUST_ARRIVE,
    ARRIVAL_FIGHT,
    BREAK_IN,
    FLANK_DISTANCE,
    MOP_UP,
    REGROUP,
    SAIL_TIMEOUT,
    STAGE_FIGHT,
    Action,
    Draft,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    cast_groups,
    guard,
    proven,
    rearm,
    stage,
    timed,
)

__all__ = [
    "amphibious_raid",
    "naval_bombardment",
    "naval_hunt",
    "naval_line",
]


def naval_line() -> Script:
    """Stage fleet at sea and engage coastal and water targets."""
    lines = (
        stage(closer=0)
        .maybe(70, guard(STAGE_FIGHT))
        .then(
            *proven(BREAK_IN, attack(Quarry.ANYTHING)),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.NAVAL_LINE, "Navy", lines)


def naval_hunt() -> Script:
    """Submarine and anti-ship hunter-killer pack."""
    hunt = attack(Quarry.VEHICLES)
    lines = (*proven(BREAK_IN, hunt), hunt, *MOP_UP)
    return Script(ScriptCode.NAVAL_HUNT, "Sub Hunt", lines)


def naval_bombardment() -> Script:
    """Rearm naval guns and shell coastal defences and structures."""
    lines = (
        *rearm(),
        *proven(BREAK_IN, attack(Quarry.DEFENSES)),
        attack(Quarry.DEFENSES),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )
    return Script(ScriptCode.NAVAL_BOMBARDMENT, "Bombardment", lines)


def amphibious_raid(casts: tuple[int, ...]) -> Script:
    """Cross rivers or bays to hit the undefended rear of the base."""
    lines = (
        Draft()
        .then(REGROUP, (Action.MOVE_DISTANCE, FLANK_DISTANCE), ALL_MUST_ARRIVE)
        .either(
            50,
            timed(
                SAIL_TIMEOUT,
                (Action.MOVE_TO_FAR_ENEMY, Target.NON_DEFENSIVE_STRUCTURES),
            ),
            timed(SAIL_TIMEOUT, (Action.MOVE_TO_FAR_ENEMY, Target.POWER)),
        )
        .then(
            guard(ARRIVAL_FIGHT),
            *cast_groups(casts),
            *proven(BREAK_IN, attack(Quarry.POWER)),
            attack(Quarry.FACTORIES),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.AMPHIBIOUS_RAID, "Amphibious Raid", lines)
