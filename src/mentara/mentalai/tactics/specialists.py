"""Scripts for units whose work is not their gun."""

from mentara.mentalai.tactics._script import (
    ESCORT_STOP,
    ESCORT_STOPS,
    ESCORT_TIMEOUT,
    HUNT_PROOF,
    MOP_UP,
    REGROUP,
    STAGE_TIMEOUT,
    Action,
    Quarry,
    Script,
    ScriptCode,
    Target,
    attack,
    cast_groups,
    guard,
    post_lines,
    proven,
    stage,
    timed,
)

__all__ = [
    "psychic_assault",
    "psychic_post",
    "support_escort",
]


def psychic_assault(casts: tuple[int, ...]) -> Script:
    """Mind-control enemy vehicles first, then infantry (`0,q`)."""
    lines = (
        stage(closer=50)
        .then(
            *cast_groups(casts),
            *proven(HUNT_PROOF, attack(Quarry.VEHICLES)),
            attack(Quarry.INFANTRY),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.PSYCHIC_ASSAULT, "Psychic Assault", lines)


def psychic_post() -> Script:
    """Mind controllers posted beside base defences."""
    return Script(ScriptCode.PSYCHIC_POST, "Psychic Post", post_lines(Target.DEFENSES))


def support_escort(front_list: int) -> Script:
    """Join forward vanguards and cover them under Area Guard."""
    follow = (
        *timed(ESCORT_TIMEOUT, (Action.MOVE_TO_OWN_LISTED, front_list)),
        guard(ESCORT_STOP),
    )
    lines = (
        REGROUP,
        *timed(STAGE_TIMEOUT, (Action.MOVE_TO_FAR_OWN_LISTED, front_list)),
        guard(ESCORT_STOP),
        *follow * ESCORT_STOPS,
    )
    return Script(
        ScriptCode.SUPPORT_ESCORT_BASE + front_list,
        "Support Column",
        lines,
    )
