"""Combined-arms assaults: lines, sieges and superweapon pushes."""

from typing import Final

from mentara.mentalai.tactics._script import (
    ALL_MUST_ARRIVE,
    ARRIVAL_FIGHT,
    BONUS_WEIGHT,
    BREAK_IN,
    CLOSER_OFFSET,
    CLOSER_TIMEOUT,
    FLANK_DISTANCE,
    FLANK_TIMEOUT,
    HUNT,
    HUNT_PROOF,
    KILL_REWARD,
    MOP_UP,
    PUSH_PAUSE,
    REGROUP,
    RETURN_SCRIPT,
    STAGE_FIGHT,
    STAGE_TIMEOUT,
    STRIKE_WINDOW,
    SUCCESS,
    Action,
    Draft,
    Lines,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    cast_groups,
    first_kill,
    gather,
    guard,
    proven,
    push,
    rearm,
    stage,
    strike_threat,
    timed,
)

__all__ = [
    "OPENING_PLAYBOOKS",
    "boost_assault",
    "chrono_assault",
    "direct_assault",
    "flank_assault",
    "fortress_breaker",
    "hunt_assault",
    "iron_curtain_assault",
    "playbook_assault",
    "siege_assault",
    "turtle_bypass",
    "urban_sweep",
]


OPENING_PLAYBOOKS: Final[tuple[Script, ...]] = (
    Script(
        ScriptCode.OPENING_BLACKOUT,
        "Playbook Blackout",
        (
            *timed(STRIKE_WINDOW, attack(Quarry.POWER)),
            guard(PUSH_PAUSE),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.OPENING_INDUSTRIAL,
        "Playbook Industrial",
        (
            *timed(STRIKE_WINDOW, attack(Quarry.FACTORIES)),
            guard(PUSH_PAUSE),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.OPENING_URBAN,
        "Playbook Urban Clear",
        (
            *timed(STRIKE_WINDOW, attack(Quarry.OCCUPIED)),
            guard(STAGE_FIGHT),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.OPENING_ATTRITION,
        "Playbook Attrition",
        (
            *timed(CLOSER_TIMEOUT, gather(CLOSER_OFFSET)),
            guard(STAGE_FIGHT),
            *timed(STRIKE_WINDOW, attack(Quarry.VEHICLES)),
            RETURN_SCRIPT,
        ),
    ),
    Script(
        ScriptCode.OPENING_REAR_HOOK,
        "Playbook Rear Hook",
        (
            (Action.MOVE_DISTANCE, FLANK_DISTANCE),
            ALL_MUST_ARRIVE,
            *timed(FLANK_TIMEOUT, (Action.MOVE_TO_FAR_ENEMY, Target.STRUCTURES)),
            guard(STAGE_FIGHT),
            RETURN_SCRIPT,
        ),
    ),
)


def _direct_lines(casts: tuple[int, ...]) -> Lines:
    return (
        stage(closer=50)
        .maybe(70, guard(STAGE_FIGHT))
        .then(*cast_groups(casts))
        .maybe(35, *timed(STRIKE_WINDOW, attack(Quarry.FACTORIES)))
        .maybe(35, *timed(STRIKE_WINDOW, attack(Quarry.POWER)))
        .then(*push())
        .done()
    )


def direct_assault(casts: tuple[int, ...]) -> Script:
    """Stage outside the base, roll opening strikes, push in."""
    return Script(ScriptCode.DIRECT_ASSAULT, "Line", _direct_lines(casts))


def boost_assault(group: int, label: str, casts: tuple[int, ...]) -> Script:
    """Direct assault opening with a specific team-cast buff."""
    others = tuple(other for other in casts if other != group)
    return Script(
        ScriptCode.BOOST_ASSAULT_BASE + group,
        label,
        _direct_lines((group, *others)),
    )


def playbook_assault(playbook_list: int, casts: tuple[int, ...]) -> Script:
    """Stage, rearm, run a random `[AIScriptsList]` opening, push."""
    lines = (
        stage(closer=40)
        .then(
            *rearm(), (Action.PICK_SCRIPT, playbook_list), *cast_groups(casts), *push()
        )
        .done()
    )
    return Script(ScriptCode.PLAYBOOK_ASSAULT, "Playbook Line", lines)


def flank_assault(casts: tuple[int, ...]) -> Script:
    """Circle to the far side of the chosen enemy's base and strike."""

    def circle(target: Target) -> Lines:
        return (
            (Action.MOVE_DISTANCE, FLANK_DISTANCE),
            ALL_MUST_ARRIVE,
            *timed(FLANK_TIMEOUT, (Action.MOVE_TO_FAR_ENEMY, target)),
        )

    lines = (
        Draft()
        .then(REGROUP)
        .either(50, circle(Target.POWER), circle(Target.STRUCTURES))
        .maybe(70, guard(STAGE_FIGHT))
        .then(*cast_groups(casts))
        .either(
            50,
            timed(BREAK_IN, attack(Quarry.POWER)),
            timed(BREAK_IN, attack(Quarry.FACTORIES)),
        )
        .then(SUCCESS, attack(Quarry.STRUCTURES), *MOP_UP)
        .done()
    )
    return Script(ScriptCode.FLANK_ASSAULT, "Flank", lines)


def hunt_assault(casts: tuple[int, ...]) -> Script:
    """Stage, cast buffs, and send every member hunting enemy forces."""
    lines = (
        stage(closer=50)
        .then(*cast_groups(casts), *proven(HUNT_PROOF, HUNT), HUNT)
        .done()
    )
    return Script(ScriptCode.HUNT_ASSAULT, "Hunt", lines)


def siege_assault(casts: tuple[int, ...]) -> Script:
    """Rearm magazines, shell power or defences from stand-off range."""
    lines = (
        stage(closer=0)
        .then(*rearm())
        .maybe(60, guard(STAGE_FIGHT))
        .then(*cast_groups(casts))
        .maybe(40, *timed(STRIKE_WINDOW, attack(Quarry.POWER)))
        .then(
            *proven(BREAK_IN, attack(Quarry.DEFENSES)),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.SIEGE_ASSAULT, "Siege", lines)


def fortress_breaker(casts: tuple[int, ...]) -> Script:
    """Crack turtle bases: rearm, cut power, shell defences."""
    lines = (
        stage(closer=0)
        .then(*rearm(), guard(STAGE_FIGHT), *cast_groups(casts))
        .then(*timed(STRIKE_WINDOW, attack(Quarry.POWER)))
        .then(
            *proven(BREAK_IN, attack(Quarry.DEFENSES)),
            (Action.WEIGHT_UP, BONUS_WEIGHT),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.FORTRESS_BREAKER, "Fortress Breaker", lines)


def turtle_bypass() -> Script:
    """Flank around fortified defences to raze soft rear structures."""
    lines = (
        REGROUP,
        (Action.MOVE_DISTANCE, FLANK_DISTANCE),
        ALL_MUST_ARRIVE,
        *timed(
            FLANK_TIMEOUT,
            (Action.MOVE_TO_FAR_ENEMY, Target.NON_DEFENSIVE_STRUCTURES),
        ),
        (Action.REWARD, KILL_REWARD),
        *first_kill(strike_threat, Target.NON_DEFENSIVE_STRUCTURES),
        *timed(STRIKE_WINDOW, strike_threat(Target.POWER)),
        *MOP_UP,
    )
    return Script(ScriptCode.TURTLE_BYPASS, "Turtle Bypass", lines)


def urban_sweep(casts: tuple[int, ...]) -> Script:
    """Clear garrisoned structures first, eliminate survivors, push."""
    lines = (
        stage(closer=50)
        .then(
            *cast_groups(casts),
            *timed(STRIKE_WINDOW, attack(Quarry.OCCUPIED)),
            guard(STAGE_FIGHT),
            *push(),
        )
        .done()
    )
    return Script(ScriptCode.URBAN_SWEEP, "Urban Sweep", lines)


def chrono_assault(quarry: Quarry, label: str, casts: tuple[int, ...]) -> Script:
    """Chronoshift beside the top threat (`57,q`) and storm."""
    lines = (
        REGROUP,
        (Action.CHRONOSHIFT_TO_THREAT, quarry),
        guard(ARRIVAL_FIGHT),
        *cast_groups(casts),
        *proven(BREAK_IN, attack(quarry)),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )
    return Script(ScriptCode.CHRONO_ASSAULT_BASE + quarry, f"Chrono vs {label}", lines)


def iron_curtain_assault(curtain: int, casts: tuple[int, ...]) -> Script:
    """Stage, raise the Iron Curtain, and smash base defences."""
    others = tuple(group for group in casts if group != curtain)
    lines = (
        REGROUP,
        *timed(STAGE_TIMEOUT, gather()),
        *cast_groups(others),
        *cast_groups((curtain,)),
        *first_kill(strike_threat, Target.DEFENSES),
        *timed(STRIKE_WINDOW, strike_threat(Target.FACTORIES)),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )
    return Script(ScriptCode.IRON_CURTAIN_ASSAULT, "Curtain Charge", lines)
