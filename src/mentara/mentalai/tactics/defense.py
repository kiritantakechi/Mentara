"""Holding the base: watches, posts, patrols and guards."""

from mentara.mentalai.tactics._script import (
    ALERT_PAUSE,
    PATROL_STOP,
    QRF_SWEEPS,
    QRF_TIMEOUT,
    REGROUP,
    SENTRY_STOP,
    STAND_SECONDS,
    WATCH_SECONDS,
    Action,
    Script,
    ScriptCode,
    Target,
    cast_groups,
    guard,
    jump,
    post_lines,
    strike_threat,
    timed,
)

__all__ = [
    "base_patrol",
    "base_watch",
    "building_post",
    "miner_guard",
    "rapid_response",
    "sentry_patrol",
    "sky_guard",
    "tech_guard",
]


def base_watch(casts: tuple[int, ...]) -> Script:
    """Standing base-defence watch casting home superweapons."""
    lines = (REGROUP, *cast_groups(casts), guard(WATCH_SECONDS), jump(2))
    return Script(ScriptCode.BASE_WATCH, "Base Watch", lines)


def building_post(target: Target, label: str) -> Script:
    """Base-defence post guarding the house's own building class."""
    return Script(
        ScriptCode.BUILDING_POST_BASE + target,
        f"{label} Post",
        post_lines(target),
    )


def miner_guard() -> Script:
    """Mobile guard following the house's nearest harvester."""
    return Script(ScriptCode.MINER_GUARD, "Miner Guard", post_lines(Target.ORE_MINERS))


def tech_guard() -> Script:
    """Standing guard posted at captured neutral tech structures."""
    return Script(ScriptCode.TECH_GUARD, "Tech Guard", post_lines(Target.TECH))


def sky_guard() -> Script:
    """Timed anti-air stand answering enemy air unlockers."""
    return Script(ScriptCode.SKY_GUARD, "Sky Guard", (REGROUP, guard(STAND_SECONDS)))


def base_patrol() -> Script:
    """Patrol circuit between refineries and power plants."""
    lines = (
        (Action.MOVE_TO_OWN, Target.REFINERY),
        guard(PATROL_STOP),
        (Action.MOVE_TO_OWN, Target.POWER),
        guard(PATROL_STOP),
        jump(1),
    )
    return Script(ScriptCode.BASE_PATROL, "Patrol", lines)


def sentry_patrol() -> Script:
    """Counter-intel sweep across vital base structures."""
    stops = (
        Target.SUPERWEAPON,
        Target.TECH_LAB,
        Target.POWER,
        Target.CONSTRUCTION_YARD,
        Target.REFINERY,
    )
    circuit = tuple(
        line
        for stop in stops
        for line in ((Action.MOVE_TO_OWN, stop), guard(SENTRY_STOP))
    )
    return Script(ScriptCode.SENTRY_PATROL, "Sentry Patrol", (*circuit, jump(1)))


def rapid_response() -> Script:
    """Mobile vehicle QRF sweeping house and area threats."""
    sweep = (
        *timed(QRF_TIMEOUT, strike_threat(Target.HOUSE_THREATS, once=True)),
        *timed(QRF_TIMEOUT, strike_threat(Target.AREA_THREATS, once=True)),
        guard(ALERT_PAUSE),
    )
    return Script(
        ScriptCode.RAPID_RESPONSE, "Rapid Response", (REGROUP, *sweep * QRF_SWEEPS)
    )
