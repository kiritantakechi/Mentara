"""Fast raids on what a base lives on, and the strikes that blind it."""

from typing import Final

from mentara.mentalai.tactics._script import (
    BONUS_WEIGHT,
    KILL_REWARD,
    MOP_UP,
    REGROUP,
    RETURN_SCRIPT,
    STRIKE_WINDOW,
    Action,
    Draft,
    Lines,
    Script,
    ScriptCode,
    Target,
    first_kill,
    strike,
    strike_farther,
    strike_farther_threat,
    strike_threat,
    timed,
)

__all__ = [
    "RAID_PLAYBOOKS",
    "adaptive_raid",
    "anti_boom_raid",
    "blitz_raid",
    "economy_raid",
    "feint_raid",
    "power_raid",
    "sead_generator",
    "sead_inhibitor",
    "stealth_raid",
]


RAID_PLAYBOOKS: Final[tuple[Script, ...]] = (
    Script(
        ScriptCode.RAID_SOFT_SWEEP,
        "Raid Playbook Soft Sweep",
        (
            *first_kill(strike_threat, Target.NON_DEFENSIVE_STRUCTURES),
            (Action.WEIGHT_UP, BONUS_WEIGHT),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.RAID_BLACKOUT,
        "Raid Playbook Blackout",
        (
            *first_kill(strike_threat, Target.POWER),
            *timed(STRIKE_WINDOW, strike_threat(Target.RADAR_JAMMER)),
            *timed(STRIKE_WINDOW, strike_threat(Target.RADAR)),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.RAID_STARVE,
        "Raid Playbook Starve",
        (
            *first_kill(strike_threat, Target.ORE_MINERS),
            *timed(STRIKE_WINDOW, strike_threat(Target.REFINERY)),
            *timed(STRIKE_WINDOW, strike_threat(Target.ECONOMY)),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.RAID_TECH_BLIND,
        "Raid Playbook Tech Blind",
        (
            *first_kill(strike_threat, Target.TECH_LAB),
            *timed(STRIKE_WINDOW, strike_threat(Target.INHIBITORS)),
            *timed(STRIKE_WINDOW, strike_threat(Target.RADAR)),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.RAID_FAR_HARASS,
        "Raid Playbook Far Harass",
        (
            *first_kill(strike_farther_threat, Target.NON_DEFENSIVE_STRUCTURES),
            RETURN_SCRIPT,
        ),
    ),
)


def blitz_raid() -> Script:
    """Fast vehicles striking factories and the Construction Yard."""
    lines = _raid_lines(
        50, Target.VEHICLE_FACTORY, Target.BARRACKS, Target.CONSTRUCTION_YARD
    )
    return Script(ScriptCode.BLITZ_RAID, "Blitz", lines)


def economy_raid() -> Script:
    """Harvester and refinery raid in randomized order."""
    return Script(
        ScriptCode.ECONOMY_RAID,
        "Economy Raid",
        _raid_lines(60, Target.ORE_MINERS, Target.ECONOMY),
    )


def stealth_raid() -> Script:
    """Cloaked economic raid on harvesters and refineries."""
    return Script(
        ScriptCode.STEALTH_RAID,
        "Stealth Raid",
        _raid_lines(60, Target.ORE_MINERS, Target.ECONOMY),
    )


def power_raid() -> Script:
    """Black out enemy power plants and radar."""
    return Script(
        ScriptCode.POWER_RAID,
        "Power Raid",
        _raid_lines(60, Target.POWER, Target.RADAR),
    )


def _raid_lines(percent: int, first: Target, second: Target, *later: Target) -> Lines:
    def opening(target: Target, other: Target) -> Lines:
        return (*first_kill(strike, target), strike(other))

    return (
        Draft()
        .then(REGROUP)
        .either(percent, opening(first, second), opening(second, first))
        .then(*map(strike, later), *MOP_UP)
        .done()
    )


def feint_raid() -> Script:
    """Pull defenders off by hitting the farthest structures."""
    lines = (
        Draft()
        .then(REGROUP)
        .either(
            50,
            first_kill(strike_farther, Target.POWER),
            first_kill(strike_farther, Target.STRUCTURES),
        )
        .then(*MOP_UP)
        .done()
    )
    return Script(ScriptCode.FEINT_RAID, "Feint", lines)


def adaptive_raid(playbook_list: int) -> Script:
    """Regroup, execute a random `[AIScriptsList]` raid, then mop up."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        (Action.PICK_SCRIPT, playbook_list),
        *MOP_UP,
    )
    return Script(ScriptCode.ADAPTIVE_RAID, "Adaptive Raid", lines)


def anti_boom_raid() -> Script:
    """Punish greedy multi-harvester and economic-tech booms."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_threat, Target.ORE_MINERS),
        (Action.WEIGHT_UP, BONUS_WEIGHT),
        *timed(STRIKE_WINDOW, strike_threat(Target.REFINERY)),
        *timed(STRIKE_WINDOW, strike_threat(Target.ECONOMY)),
        *MOP_UP,
    )
    return Script(ScriptCode.ANTI_BOOM_RAID, "Anti-Boom Hunt", lines)


def sead_inhibitor() -> Script:
    """Suppress enemy inhibitors and radar jammers blocking deep ops."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_threat, Target.INHIBITORS),
        *timed(STRIKE_WINDOW, strike_threat(Target.RADAR_JAMMER)),
        *timed(STRIKE_WINDOW, strike_threat(Target.RADAR)),
        *MOP_UP,
    )
    return Script(ScriptCode.SEAD_INHIBITOR, "SEAD Inhibitor", lines)


def sead_generator() -> Script:
    """Destroy enemy gap and cloak generators shrouding the base."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_threat, Target.GENERATORS),
        *timed(STRIKE_WINDOW, strike_threat(Target.POWER)),
        *MOP_UP,
    )
    return Script(ScriptCode.SEAD_GENERATOR, "SEAD Generator", lines)
