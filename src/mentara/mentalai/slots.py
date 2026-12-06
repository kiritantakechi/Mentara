"""Tactical role slots and crew selection.

A `Slot` pairs an eligibility predicate over `Unit` role tags with a
tier-aware scoring function and a global `LeadershipRating` rank. For
each country and tier, `fill_seats` selects the highest-scoring units
that fit, deduplicating shared units across slots.

Global leadership hierarchy (highest leads the team and picks targets):
- Vanguard (MBTs, lead warships, armed carriers): 12
- Artillery & siege batteries: 10
- Heroes: 9
- Screen, raiders, strikers, hunters & strike aircraft: 8
- Mind controllers: 7
- Anti-air & counter-intel sentries: 6
- Transports & armour-specific counters: 5
- Medics, mechanics, detectors & effect disablers: 4
- Garrison occupiers & saboteurs: 3
- General infantry & hijackers: 2
- Engineers & infiltrators: 1
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, final
lazy from collections.abc import Iterable

from mentara.mentalai.catalog import TOP_TIER, Kind, Role
from mentara.mentalai.model import TASK_FORCE_TYPES_MAX, Member
lazy from mentara.mentalai.catalog import Unit
lazy from mentara.mentalai.model import Crew

__all__ = [
    "AIR_BOMBER",
    "AIR_DISABLER",
    "AIR_INTERCEPTOR",
    "AIR_STRIKER",
    "AIR_TRANSPORT",
    "AMPHIBIOUS_ANTI_AIR",
    "AMPHIBIOUS_RAIDER",
    "ANTI_AIR",
    "ARTILLERY",
    "COMBAT_HERO",
    "DETECTOR",
    "DISABLER",
    "EMP_BREAKER",
    "ENGINEER",
    "FIELD_SUPPORT",
    "HIJACKER",
    "INFANTRY_HERO",
    "INFILTRATOR",
    "LAND_TRANSPORT",
    "MEDIC",
    "MIND_CONTROLLER",
    "NAVAL_ANTI_AIR",
    "NAVAL_ARTILLERY",
    "NAVAL_HUNTER",
    "NAVAL_VANGUARD",
    "OCCUPIER",
    "PSIONIC_HUNTER",
    "RAIDER",
    "RIFLE_INFANTRY",
    "SABOTEUR",
    "SCREEN",
    "SEA_TRANSPORT",
    "SENTRY",
    "SIEGE",
    "SKIRMISHER",
    "STEALTH_RAIDER",
    "STORM_INFANTRY",
    "STRIKER",
    "TANK_HUNTER",
    "TEMPORAL_STRIKER",
    "TUNNEL_STRIKER",
    "TUNNEL_TRANSPORT",
    "URBAN_CLEARER",
    "VANGUARD",
    "WRECKER_HERO",
    "Seats",
    "Slot",
    "counter_slot",
    "fill_seats",
]

_COST_MIN: Final[int] = 1
_SCREEN_RANGE_MIN: Final[float] = 3.0

type _Score = Callable[[Unit, int], float]
type _Fits = Callable[[Unit], bool]


@final
@dataclass(frozen=True, slots=True)
class Slot:
    """A tactical seat in a squad.

    Attributes:
        name: Diagnostic role name.
        fits: Primary predicate deciding whether a unit qualifies.
        score: Tier-aware fitness score; higher wins.
        rank: Global `LeadershipRating` assigned to the chosen unit.
        fallback: Optional secondary predicate tried when nothing
            passes `fits`.
    """

    name: str
    fits: _Fits
    score: _Score
    rank: int
    fallback: _Fits | None = None


type Seats = tuple[tuple[Slot, int], ...]

# Units reserved for dedicated non-line errands never fill combat slots.
_SPECIAL_DUTY: Final[frozenset[Role]] = frozenset(
    {
        Role.HARVESTER,
        Role.MCV,
        Role.DEPLOYER,
        Role.ENGINEER,
        Role.INFILTRATOR,
        Role.CHARGER,
    }
)

# The scoring helpers stay together above the slots: the slot table
# calls most of them as the module loads, and the rest belong with them.


def _is_on_ground(unit: Unit) -> bool:
    return not unit.roles & {Role.AIRBORNE, Role.NAVAL}


def _is_ground_fighter(unit: Unit) -> bool:
    return _is_on_ground(unit) and not unit.roles & _SPECIAL_DUTY


def _vitality(unit: Unit) -> float:
    return math.sqrt(max(unit.strength, 1) / 100)


def _cost(unit: Unit) -> float:
    return float(max(unit.cost, _COST_MIN))


def _cheapest(unit: Unit, _tier: int) -> float:
    return 1.0 / _cost(unit)


def _vanguard_score(unit: Unit, tier: int) -> float:
    # Top-tier waves buy raw hull power; earlier tiers buy cost-value.
    exponent = 0.0 if tier >= TOP_TIER else 0.5
    return unit.strength * unit.firepower.vehicle / math.pow(_cost(unit), exponent)


def _is_combat_vehicle(unit: Unit, *, allow_carrier: bool = False) -> bool:
    # `Gunner` IFVs need a seated passenger (`mounted_carriers`) for
    # their real weapon, and empty transports carry rank 12 from
    # carrier squads, so raids exclude both.
    excluded = {Role.ARTILLERY, Role.HERO, Role.GUNNER}
    if not allow_carrier:
        excluded.add(Role.TRANSPORT)
    return (
        _is_ground_fighter(unit)
        and unit.kind is Kind.VEHICLE
        and unit.has(Role.ARMED)
        and bool(unit.roles & {Role.ANTI_ARMOR, Role.GENERALIST})
        and not unit.roles & excluded
    )


def _screen_fits(unit: Unit) -> bool:
    fire = unit.firepower
    return (
        _is_ground_fighter(unit)
        and unit.has(Role.ARMED)
        and fire.range >= _SCREEN_RANGE_MIN
        and (
            unit.has(Role.ANTI_INFANTRY)
            or (unit.has(Role.GENERALIST) and fire.infantry >= fire.vehicle)
        )
        and not unit.roles & {Role.ARTILLERY, Role.HERO, Role.TRANSPORT, Role.GUNNER}
    )


def _anti_air_score(unit: Unit, _tier: int) -> float:
    dedicated = 2.0 if unit.has(Role.ANTI_AIR_ONLY) else 1.0
    return unit.firepower.air / _cost(unit) * _vitality(unit) * dedicated


def _artillery_score(unit: Unit, _tier: int) -> float:
    fire = unit.firepower
    best = max(fire.infantry, fire.vehicle, fire.building)
    return fire.range * best * _vitality(unit) / _cost(unit)


def _siege_score(unit: Unit, _tier: int) -> float:
    fire = unit.firepower
    return fire.range * fire.building * _vitality(unit) / _cost(unit)


# --- Line, Escort & Base Security ------------------------------------

VANGUARD: Final[Slot] = Slot(
    "vanguard",
    lambda u: _is_ground_fighter(u) and u.has(Role.MBT) and not u.has(Role.HERO),
    _vanguard_score,
    rank=12,
    fallback=lambda u: _is_combat_vehicle(u, allow_carrier=True),
)
SCREEN: Final[Slot] = Slot(
    "screen",
    _screen_fits,
    lambda u, _t: u.firepower.infantry / _cost(u) * _vitality(u),
    rank=8,
)
TANK_HUNTER: Final[Slot] = Slot(
    "tank hunter",
    lambda u: (
        u.kind is Kind.INFANTRY
        and _is_ground_fighter(u)
        and u.has(Role.ARMED)
        and u.firepower.vehicle > 0
        and not u.has(Role.HERO)
    ),
    lambda u, _t: u.firepower.vehicle * _vitality(u) / _cost(u),
    rank=8,
)
ANTI_AIR: Final[Slot] = Slot(
    "anti-air",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.ANTI_AIR)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    _anti_air_score,
    rank=6,
)
FIELD_SUPPORT: Final[Slot] = Slot(
    "field support",
    lambda u: _is_ground_fighter(u) and bool(u.roles & {Role.HEALER, Role.REPAIRER}),
    _cheapest,
    rank=4,
)
MEDIC: Final[Slot] = Slot(
    "medic",
    lambda u: _is_ground_fighter(u) and u.kind is Kind.INFANTRY and u.has(Role.HEALER),
    _cheapest,
    rank=4,
)
DETECTOR: Final[Slot] = Slot(
    "detector",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.DETECTOR, Role.ARMED)
        and u.firepower.range >= _SCREEN_RANGE_MIN
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (u.firepower.infantry + u.firepower.vehicle) / _cost(u),
    rank=4,
)
SENTRY: Final[Slot] = Slot(
    "sentry",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.DISGUISE_DETECTOR, Role.ARMED)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (
        u.speed * (u.firepower.infantry + u.firepower.vehicle + 10.0) / _cost(u)
    ),
    rank=6,
)

# --- Fire Support, Breakers & Psionics -------------------------------

ARTILLERY: Final[Slot] = Slot(
    "artillery",
    lambda u: _is_ground_fighter(u) and u.has(Role.ARTILLERY) and not u.has(Role.HERO),
    _artillery_score,
    rank=10,
)
SIEGE: Final[Slot] = Slot(
    "siege",
    lambda u: _is_ground_fighter(u) and u.has(Role.SIEGE) and not u.has(Role.HERO),
    _siege_score,
    rank=10,
)
URBAN_CLEARER: Final[Slot] = Slot(
    "urban clearer",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.ANTI_GARRISON, Role.ARMED)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (
        (u.firepower.building + u.firepower.infantry) * _vitality(u) / _cost(u)
    ),
    rank=8,
)
DISABLER: Final[Slot] = Slot(
    "disabler",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.EFFECT)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER, Role.BOMBER}
    ),
    lambda u, _t: _vitality(u) / _cost(u) * (1.0 if u.has(Role.ARMED) else 3.0),
    rank=4,
)
EMP_BREAKER: Final[Slot] = Slot(
    "emp breaker",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.EMP)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER, Role.BOMBER}
    ),
    lambda u, _t: (u.firepower.range + 1.0) * _vitality(u) / _cost(u),
    rank=4,
    fallback=DISABLER.fits,
)
MIND_CONTROLLER: Final[Slot] = Slot(
    "mind controller",
    lambda u: (
        _is_on_ground(u)
        and u.has(Role.MIND_CONTROL)
        and not u.roles & (_SPECIAL_DUTY | {Role.HERO})
    ),
    lambda u, _t: u.strength / _cost(u),
    rank=7,
)
PSIONIC_HUNTER: Final[Slot] = Slot(
    "psionic hunter",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.PSIONIC_IMMUNE, Role.ARMED)
        and u.firepower.building > 0
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (
        (max(u.firepower.infantry, u.firepower.vehicle) + u.firepower.building)
        * _vitality(u)
        / _cost(u)
    ),
    rank=8,
    fallback=lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.PSIONIC_IMMUNE, Role.ARMED)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
)

# --- Mobile Raids & Special Locomotion -------------------------------

RAIDER: Final[Slot] = Slot(
    "raider",
    _is_combat_vehicle,
    lambda u, _t: u.firepower.vehicle * u.speed / _cost(u),
    rank=8,
)
STRIKER: Final[Slot] = Slot(
    "striker",
    lambda u: _is_combat_vehicle(u) and u.firepower.building > 0,
    lambda u, _t: u.firepower.building * u.speed / _cost(u),
    rank=8,
)
SKIRMISHER: Final[Slot] = Slot(
    "skirmisher",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.ARMED)
        and u.firepower.building > 0
        and not u.roles & {Role.ARTILLERY, Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (
        u.speed * max(u.firepower.infantry, u.firepower.vehicle) / math.sqrt(_cost(u))
    ),
    rank=8,
)
STEALTH_RAIDER: Final[Slot] = Slot(
    "stealth raider",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.STEALTH, Role.ARMED)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (u.firepower.vehicle + u.firepower.building) / _cost(u),
    rank=8,
)
AMPHIBIOUS_RAIDER: Final[Slot] = Slot(
    "amphibious raider",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.AMPHIBIOUS, Role.ARMED)
        and (u.firepower.building > 0 or u.firepower.vehicle > 0)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (
        (u.firepower.building + u.firepower.vehicle) * u.speed * _vitality(u) / _cost(u)
    ),
    rank=8,
)
AMPHIBIOUS_ANTI_AIR: Final[Slot] = Slot(
    "amphibious anti-air",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.AMPHIBIOUS, Role.ANTI_AIR)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    _anti_air_score,
    rank=6,
)
TUNNEL_STRIKER: Final[Slot] = Slot(
    "tunnel striker",
    lambda u: (
        _is_ground_fighter(u)
        and u.has(Role.SUBTERRANEAN, Role.ARMED)
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER}
    ),
    lambda u, _t: (
        (u.firepower.vehicle + u.firepower.building) * _vitality(u) / _cost(u)
    ),
    rank=8,
)
TEMPORAL_STRIKER: Final[Slot] = Slot(
    "temporal striker",
    lambda u: (
        _is_ground_fighter(u)
        and bool(u.roles & {Role.TEMPORAL, Role.TELEPORTER})
        and bool(u.roles & {Role.ARMED, Role.EFFECT})
        and not u.roles & {Role.HERO, Role.TRANSPORT, Role.GUNNER, Role.BOMBER}
    ),
    lambda u, _t: (
        (u.firepower.range + 1.0)
        * _vitality(u)
        / _cost(u)
        * (3.0 if u.has(Role.TEMPORAL) else 1.0)
    ),
    rank=8,
)

# --- Heroes ----------------------------------------------------------

COMBAT_HERO: Final[Slot] = Slot(
    "combat hero",
    lambda u: (
        u.has(Role.HERO)
        and bool(u.roles & {Role.ARMED, Role.EFFECT})
        and not u.roles & _SPECIAL_DUTY
    ),
    lambda u, _t: (
        u.strength + u.firepower.infantry + u.firepower.vehicle + u.firepower.building
    ),
    rank=9,
)
INFANTRY_HERO: Final[Slot] = Slot(
    "infantry hero",
    lambda u: (
        u.kind is Kind.INFANTRY
        and _is_ground_fighter(u)
        and u.has(Role.HERO, Role.ARMED)
    ),
    lambda u, _t: u.firepower.infantry + u.firepower.vehicle + u.firepower.building,
    rank=9,
)
WRECKER_HERO: Final[Slot] = Slot(
    "wrecker hero",
    lambda u: INFANTRY_HERO.fits(u) and u.firepower.building > 0,
    lambda u, _t: u.firepower.building,
    rank=INFANTRY_HERO.rank,
)

# --- Infantry, Saboteurs & Covert Agents -----------------------------

RIFLE_INFANTRY: Final[Slot] = Slot(
    "rifle infantry",
    lambda u: (
        u.kind is Kind.INFANTRY and _is_ground_fighter(u) and not u.has(Role.HERO)
    ),
    _cheapest,
    rank=2,
)
STORM_INFANTRY: Final[Slot] = Slot(
    "storm infantry",
    lambda u: RIFLE_INFANTRY.fits(u) and u.firepower.building > 0,
    lambda u, _t: u.firepower.building * u.strength / _cost(u),
    rank=SCREEN.rank,
)
OCCUPIER: Final[Slot] = Slot(
    "occupier",
    lambda u: (
        u.kind is Kind.INFANTRY
        and _is_ground_fighter(u)
        and u.has(Role.OCCUPIER, Role.ARMED)
    ),
    lambda u, _t: max(u.firepower.infantry, u.firepower.vehicle) / _cost(u),
    rank=3,
)
SABOTEUR: Final[Slot] = Slot(
    "saboteur",
    lambda u: (
        u.kind is Kind.INFANTRY
        and _is_on_ground(u)
        and u.has(Role.BOMBER)
        and not u.roles & {Role.HERO, Role.INFILTRATOR}
    ),
    _cheapest,
    rank=3,
)
ENGINEER: Final[Slot] = Slot(
    "engineer",
    lambda u: u.kind is Kind.INFANTRY and u.has(Role.ENGINEER),
    _cheapest,
    rank=1,
)
INFILTRATOR: Final[Slot] = Slot(
    "infiltrator",
    lambda u: u.kind is Kind.INFANTRY and u.has(Role.INFILTRATOR),
    _cheapest,
    rank=1,
)
HIJACKER: Final[Slot] = Slot(
    "hijacker",
    lambda u: u.kind is Kind.INFANTRY and u.has(Role.HIJACKER),
    _cheapest,
    rank=2,
)

# --- Air Power -------------------------------------------------------

AIR_STRIKER: Final[Slot] = Slot(
    "air striker",
    lambda u: (
        u.has(Role.AIRBORNE, Role.ARMED)
        and not u.roles & (_SPECIAL_DUTY | {Role.HERO, Role.NAVAL})
    ),
    lambda u, _t: (
        max(u.firepower.infantry, u.firepower.vehicle, u.firepower.building) / _cost(u)
    ),
    rank=8,
)
AIR_BOMBER: Final[Slot] = Slot(
    "air bomber",
    lambda u: AIR_STRIKER.fits(u) and u.firepower.building > 0,
    lambda u, _t: u.firepower.building * u.strength,
    rank=AIR_STRIKER.rank,
)
AIR_DISABLER: Final[Slot] = Slot(
    "air disabler",
    lambda u: (
        u.has(Role.AIRBORNE, Role.EFFECT)
        and not u.roles & (_SPECIAL_DUTY | {Role.ARMED, Role.HERO, Role.NAVAL})
    ),
    lambda u, _t: _vitality(u) / _cost(u),
    rank=4,
)
AIR_INTERCEPTOR: Final[Slot] = Slot(
    "air interceptor",
    lambda u: (
        u.has(Role.AIRBORNE, Role.ANTI_AIR)
        and not u.roles & (_SPECIAL_DUTY | {Role.HERO, Role.NAVAL, Role.TRANSPORT})
    ),
    lambda u, _t: u.firepower.air * u.speed / _cost(u),
    rank=8,
)

# --- Naval Power -----------------------------------------------------

NAVAL_VANGUARD: Final[Slot] = Slot(
    "naval vanguard",
    lambda u: (
        u.has(Role.NAVAL, Role.ARMED)
        and u.firepower.building > 0
        and not u.roles & (_SPECIAL_DUTY | {Role.TRANSPORT})
    ),
    lambda u, _t: (
        u.strength
        * max(u.firepower.vehicle, u.firepower.building)
        / math.sqrt(_cost(u))
    ),
    rank=12,
)
NAVAL_HUNTER: Final[Slot] = Slot(
    "naval hunter",
    lambda u: (
        u.has(Role.NAVAL, Role.ARMED)
        and bool(u.roles & {Role.ANTI_ARMOR, Role.GENERALIST})
        and not u.roles & (_SPECIAL_DUTY | {Role.TRANSPORT, Role.ARTILLERY})
    ),
    lambda u, _t: u.firepower.vehicle * _vitality(u) / _cost(u),
    rank=12,
)
NAVAL_ARTILLERY: Final[Slot] = Slot(
    "naval artillery",
    lambda u: (
        u.has(Role.NAVAL, Role.ARTILLERY)
        and u.firepower.building > 0
        and not u.roles & _SPECIAL_DUTY
    ),
    _siege_score,
    rank=10,
)
NAVAL_ANTI_AIR: Final[Slot] = Slot(
    "naval anti-air",
    lambda u: u.has(Role.NAVAL, Role.ANTI_AIR) and not u.roles & _SPECIAL_DUTY,
    _anti_air_score,
    rank=6,
)

# --- Cross-Domain Transports -----------------------------------------

# Each route has transports of its own: one that tunnels rides the
# tunnel route, not this one.
LAND_TRANSPORT: Final[Slot] = Slot(
    "land transport",
    lambda u: (
        _is_on_ground(u)
        and u.kind is Kind.VEHICLE
        and u.has(Role.TRANSPORT)
        and u.size_limit > 0
        and not u.roles & (_SPECIAL_DUTY | {Role.SUBTERRANEAN})
    ),
    lambda u, _t: u.passengers * u.speed * _vitality(u) / _cost(u),
    rank=5,
)
AIR_TRANSPORT: Final[Slot] = Slot(
    "air transport",
    lambda u: u.has(Role.AIRBORNE, Role.TRANSPORT) and u.size_limit > 0,
    lambda u, _t: u.passengers * u.speed,
    rank=5,
)
SEA_TRANSPORT: Final[Slot] = Slot(
    "sea transport",
    lambda u: (
        u.has(Role.NAVAL, Role.TRANSPORT, Role.AMPHIBIOUS)
        and u.size_limit > 0
        and not u.roles & _SPECIAL_DUTY
    ),
    LAND_TRANSPORT.score,
    rank=5,
)
TUNNEL_TRANSPORT: Final[Slot] = Slot(
    "tunnel transport",
    lambda u: (
        _is_on_ground(u)
        and u.kind is Kind.VEHICLE
        and u.has(Role.SUBTERRANEAN, Role.TRANSPORT)
        and u.size_limit > 0
        and not u.roles & _SPECIAL_DUTY
    ),
    LAND_TRANSPORT.score,
    rank=5,
)


def counter_slot(armor: str, *, airborne: bool, naval: bool) -> Slot:
    """Build a slot scoring units by cost-adjusted DPS vs one armour.

    Args:
        armor: Target armour type name, lower-case.
        airborne: Whether the target flies (uses anti-air firepower).
        naval: Whether the target is a ship (selects warships).

    Returns:
        The specialized counter `Slot`.
    """

    def damage(unit: Unit) -> float:
        fire = unit.firepower
        table = fire.air_against if airborne else fire.against
        return table.get(armor, 0.0)

    def fits(unit: Unit) -> bool:
        if unit.roles & (_SPECIAL_DUTY | {Role.HERO, Role.TRANSPORT, Role.GUNNER}):
            return False
        if airborne and not unit.has(Role.ANTI_AIR):
            return False
        if not airborne and not unit.has(Role.ARMED):
            return False
        place = unit.has(Role.NAVAL) if naval else _is_on_ground(unit)
        return place and damage(unit) > 0

    return Slot(
        f"counter {armor}",
        fits,
        lambda u, _t: damage(u) * _vitality(u) / _cost(u),
        rank=5,
    )


def fill_seats(
    seats: Seats,
    units: Iterable[Unit],
    tier: int,
    *,
    required: Iterable[Slot] = (),
    rank: int = 0,
) -> Crew | None:
    """Fill a squad's seats from the units a country fields.

    Each seat selects its highest-scoring candidate; a unit already
    selected by an earlier seat merges its count and keeps the higher
    leadership rank. `DETECTOR` is skipped when another chosen unit
    already carries sensors.

    Args:
        seats: Ordered `(Slot, count)` pairs, vanguard first.
        units: Candidate units available to the country.
        tier: Tier the squad is built for.
        required: Slots that must be filled for the squad to form.
        rank: Variant index (`0` = best choice, `1` = second-best, ...).

    Returns:
        Sorted `Crew` (highest rank first), or `None` if a required
        slot cannot be filled (no unit fits it, or the six member
        types a TaskForce holds are taken) or no seats match.
    """
    pool = tuple(u for u in units if not u.has(Role.PLAYER_VERSION))
    needed = frozenset(required)
    chosen: dict[str, Member] = {}
    for slot, count in seats:
        if slot is DETECTOR and any(
            member.unit.has(Role.DETECTOR) for member in chosen.values()
        ):
            continue
        candidates = [u for u in pool if slot.fits(u)]
        if not candidates and slot.fallback is not None:
            candidates = [u for u in pool if slot.fallback(u)]
        if not candidates:
            if slot in needed:
                return None
            continue
        ordered = sorted(candidates, key=lambda u: (slot.score(u, tier), u.id))
        best = ordered[max(len(ordered) - 1 - rank, 0)]
        seated = chosen.get(best.id)
        if seated is None and len(chosen) >= TASK_FORCE_TYPES_MAX:
            # No room for a seventh type: a squad that needs this seat
            # does not form without it.
            if slot in needed:
                return None
            continue
        chosen[best.id] = (
            Member(count, best, slot.rank)
            if seated is None
            else Member(seated.count + count, best, max(seated.rank, slot.rank))
        )
    crew = sorted(chosen.values(), key=lambda member: -member.rank)
    return tuple(crew) or None
