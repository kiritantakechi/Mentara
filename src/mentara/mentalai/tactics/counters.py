"""Answers to what the enemy fields, builds or loses."""

from mentara.mentalai.tactics._script import (
    COUNTER_PAUSE,
    DEPLOY,
    KILL_REWARD,
    MOP_UP,
    REGROUP,
    STRIKE_WINDOW,
    Action,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    cast_groups,
    first_kill,
    guard,
    stage,
    strike_listed,
    strike_threat,
    timed,
    wreck_building,
)

__all__ = [
    "air_snipe",
    "counter_hunt",
    "mcv_redeployment",
    "psionic_hunt",
    "superweapon_snipe",
    "tech_decapitation",
]


def counter_hunt(armor: str, target_list: int) -> Script:
    """Hunt enemy units listed in `[AITargetTypes][target_list]`."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_listed, target_list),
        guard(COUNTER_PAUSE),
        *MOP_UP,
    )
    return Script(
        ScriptCode.COUNTER_HUNT_BASE + target_list,
        f"Counter {armor}",
        lines,
    )


def psionic_hunt() -> Script:
    """Psionic-immune hunters eliminating enemy mind controllers."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_threat, Target.MIND_CONTROLLER),
        *timed(STRIKE_WINDOW, strike_threat(Target.AREA_THREATS)),
        *MOP_UP,
    )
    return Script(ScriptCode.PSIONIC_HUNT, "Psionic Hunt", lines)


def superweapon_snipe(casts: tuple[int, ...]) -> Script:
    """Ground strike group prioritizing enemy strategic superweapons."""
    lines = (
        stage(closer=50)
        .then(
            *cast_groups(casts),
            (Action.REWARD, KILL_REWARD * 2),
            *first_kill(strike_threat, Target.SUPERWEAPON),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.SUPERWEAPON_SNIPE, "Superweapon Snipe", lines)


def air_snipe(building: str, index: int) -> Script:
    """Urgent bomber scramble sniping an enemy superweapon by index."""
    return Script(
        ScriptCode.AIR_SNIPE_BASE + index,
        f"Air Snipe {building}",
        wreck_building(index),
    )


def tech_decapitation() -> Script:
    """Snipe an enemy's upgraded tech lab, superweapon and power."""
    lines = (
        REGROUP,
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_threat, Target.TECH_LAB),
        *timed(STRIKE_WINDOW, strike_threat(Target.SUPERWEAPON)),
        *timed(STRIKE_WINDOW, strike_threat(Target.POWER)),
        *MOP_UP,
    )
    return Script(ScriptCode.TECH_DECAPITATION, "Tech Decapitate", lines)


def mcv_redeployment() -> Script:
    """Unpack a replacement MCV into a Construction Yard."""
    return Script(ScriptCode.MCV_REDEPLOYMENT, "Redeploy MCV", (DEPLOY,))
