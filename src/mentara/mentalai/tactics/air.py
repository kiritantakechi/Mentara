"""What aircraft fly: strikes, hunts, support, cover and intercepts."""

from typing import Final
lazy from collections.abc import Mapping

from mentara.mentalai.catalog import Aim
from mentara.mentalai.tactics._script import (
    ALERT_PAUSE,
    ALERT_SWEEPS,
    KILL_REWARD,
    MOP_UP,
    SORTIE_WINDOW,
    STAND_SECONDS,
    Action,
    Draft,
    Lines,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    guard,
    post_lines,
    proven,
    strike,
    timed,
)

__all__ = [
    "air_cover",
    "air_intercept",
    "air_strike",
    "air_support",
    "miner_hunt",
]


_AIR_SPEC: Final[Mapping[Aim, tuple[ScriptCode, Quarry, Quarry]]] = frozendict(
    {
        Aim.VEHICLES: (
            ScriptCode.AIR_STRIKE_VEHICLES,
            Quarry.VEHICLES,
            Quarry.DEFENSES,
        ),
        Aim.INFANTRY: (
            ScriptCode.AIR_STRIKE_INFANTRY,
            Quarry.INFANTRY,
            Quarry.OCCUPIED,
        ),
        Aim.BUILDINGS: (
            ScriptCode.AIR_STRIKE_BUILDINGS,
            Quarry.DEFENSES,
            Quarry.STRUCTURES,
        ),
    }
)


def air_strike(aim: Aim) -> Script:
    """Aircraft strike package against the class it hurts most."""
    code, first, second = _AIR_SPEC[aim]

    def opening(quarry: Quarry, other: Quarry) -> Lines:
        return (
            *timed(SORTIE_WINDOW, attack(quarry)),
            *proven(SORTIE_WINDOW, attack(other)),
        )

    lines = (
        Draft()
        .either(65, opening(first, second), opening(second, first))
        .then(attack(first), attack(second), *MOP_UP)
        .done()
    )
    return Script(code, f"Air Strike vs {first.name.lower()}", lines)


def miner_hunt() -> Script:
    """Undocked anti-armour aircraft hunting harvesters and escorts."""
    lines = (
        *timed(SORTIE_WINDOW, attack(Quarry.HARVESTERS)),
        *proven(SORTIE_WINDOW, attack(Quarry.VEHICLES)),
        attack(Quarry.HARVESTERS),
        *MOP_UP,
    )
    return Script(ScriptCode.MINER_HUNT, "Miner Hunt", lines)


def air_support() -> Script:
    """Undocked gunships answering threats to the house anywhere."""
    answer = (
        *timed(SORTIE_WINDOW, strike(Target.HOUSE_THREATS, once=True)),
        guard(ALERT_PAUSE),
    )
    return Script(ScriptCode.AIR_SUPPORT, "Air Support", answer * ALERT_SWEEPS)


def air_intercept() -> Script:
    """Fighters hunting enemy aircraft in the air or on pads."""
    lines = (
        (Action.REWARD, KILL_REWARD),
        *timed(STAND_SECONDS, strike(Target.AIR_UNITS)),
    )
    return Script(ScriptCode.AIR_INTERCEPT, "Intercept", lines)


def air_cover() -> Script:
    """Undocked anti-air flight posted over the base defences."""
    return Script(ScriptCode.AIR_COVER, "Air Cover", post_lines(Target.DEFENSES))
