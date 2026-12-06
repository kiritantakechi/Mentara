"""Scripts for the units no slot seats: one job for every unit."""

from typing import Final
lazy from collections.abc import Mapping

from mentara.mentalai.catalog import Aim
from mentara.mentalai.tactics._script import (
    BOARD,
    CERTAIN,
    DEPLOY,
    DISMOUNT,
    MOP_UP,
    RAID_PROOF,
    REGROUP,
    STAGE_FIGHT,
    STAGE_TIMEOUT,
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
    stage,
    strike,
)

__all__ = [
    "curtain_charge",
    "forward_deployment",
    "home_emplacement",
    "mechanised_assault",
    "mounted_assault",
    "sabotage_raid",
    "suicide_charge",
    "yard_decapitation",
]


def yard_decapitation(casts: tuple[int, ...]) -> Script:
    """Hero-led strike targeting enemy Construction Yards first."""
    lines = (
        stage(closer=50)
        .then(
            *cast_groups(casts),
            *first_kill(strike, Target.CONSTRUCTION_YARD),
            attack(Quarry.FACTORIES),
            attack(Quarry.STRUCTURES),
            *MOP_UP,
        )
        .done()
    )
    return Script(ScriptCode.YARD_DECAPITATION, "Decapitation", lines)


def forward_deployment() -> Script:
    """Stage outside the enemy base and unpack forward (`9,0`)."""
    lines = stage(closer=50).then(DEPLOY, SUCCESS, *MOP_UP).done()
    return Script(ScriptCode.FORWARD_DEPLOYMENT, "Forward Deploy", lines)


def home_emplacement() -> Script:
    """Unpack deployable turrets or sweepers beside home defences."""
    lines = ((Action.MOVE_TO_OWN, Target.DEFENSES), DEPLOY, SUCCESS)
    return Script(ScriptCode.HOME_EMPLACEMENT, "Emplace", lines)


_SABOTAGE_SPEC: Final[Mapping[Aim, tuple[ScriptCode, Quarry, Quarry]]] = frozendict(
    {
        Aim.VEHICLES: (
            ScriptCode.SABOTAGE_RAID_VEHICLES,
            Quarry.VEHICLES,
            Quarry.HARVESTERS,
        ),
        Aim.INFANTRY: (
            ScriptCode.SABOTAGE_RAID_INFANTRY,
            Quarry.INFANTRY,
            Quarry.OCCUPIED,
        ),
        Aim.BUILDINGS: (
            ScriptCode.SABOTAGE_RAID_BUILDINGS,
            Quarry.POWER,
            Quarry.FACTORIES,
        ),
    }
)


def sabotage_raid(aim: Aim) -> Script:
    """IvanBomb saboteurs planting charges on vanilla quarries."""
    code, first, second = _SABOTAGE_SPEC[aim]

    def opening(quarry: Quarry, other: Quarry) -> Lines:
        return (*proven(RAID_PROOF, attack(quarry)), attack(other))

    lines = (
        Draft()
        .then(REGROUP)
        .either(50, opening(first, second), opening(second, first))
        .then(attack(first), attack(second), *MOP_UP)
        .done()
    )
    return Script(code, f"Bombing {aim}", lines)


def mounted_assault(casts: tuple[int, ...]) -> Script:
    """Board own IFVs or open-topped carriers (`10103`) and push."""
    lines = (
        Draft()
        .then(REGROUP, BOARD)
        .gather(closer=50)
        .maybe(70, guard(STAGE_FIGHT))
        .then(*cast_groups(casts), *push())
        .done()
    )
    return Script(ScriptCode.MOUNTED_ASSAULT, "Mounted Line", lines)


def mechanised_assault(casts: tuple[int, ...]) -> Script:
    """Ride closed carriers to the gate, dismount (`8,0`), push."""
    lines = (
        Draft()
        .then(REGROUP, BOARD)
        .gather(closer=CERTAIN)
        .then(DISMOUNT, *cast_groups(casts), *push())
        .done()
    )
    return Script(ScriptCode.MECHANISED_ASSAULT, "Mechanised Line", lines)


_CHARGE_SPEC: Final[Mapping[Aim, tuple[ScriptCode, ScriptCode, Quarry, Quarry]]] = (
    frozendict(
        {
            Aim.VEHICLES: (
                ScriptCode.SUICIDE_CHARGE_VEHICLES,
                ScriptCode.CURTAIN_CHARGE_VEHICLES,
                Quarry.VEHICLES,
                Quarry.STRUCTURES,
            ),
            Aim.INFANTRY: (
                ScriptCode.SUICIDE_CHARGE_INFANTRY,
                ScriptCode.CURTAIN_CHARGE_INFANTRY,
                Quarry.INFANTRY,
                Quarry.VEHICLES,
            ),
            Aim.BUILDINGS: (
                ScriptCode.SUICIDE_CHARGE_BUILDINGS,
                ScriptCode.CURTAIN_CHARGE_BUILDINGS,
                Quarry.FACTORIES,
                Quarry.STRUCTURES,
            ),
        }
    )
)


def suicide_charge(aim: Aim, casts: tuple[int, ...]) -> Script:
    """Drive suicide or deploy-fire chargers at their quarry."""
    code, _curtain_code, first, second = _CHARGE_SPEC[aim]
    return Script(code, f"Charge vs {aim}", _charge_lines(first, second, casts))


def curtain_charge(aim: Aim, casts: tuple[int, ...], curtain: int) -> Script:
    """Drive vehicle chargers in under the Iron Curtain."""
    _code, curtain_code, first, second = _CHARGE_SPEC[aim]
    return Script(
        curtain_code,
        f"Curtain Charge vs {aim}",
        _charge_lines(first, second, (*casts, curtain)),
    )


def _charge_lines(first: Quarry, second: Quarry, casts: tuple[int, ...]) -> Lines:
    return (
        REGROUP,
        *proven(STAGE_TIMEOUT, gather()),
        *cast_groups(casts),
        attack(first),
        attack(second),
        *MOP_UP,
    )
