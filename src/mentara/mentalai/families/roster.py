"""Full-roster doctrines ensuring every combat unit takes the field.

Covers heroes, forward/home deployers, IvanBomb saboteurs, IFV and
armoured carriers, suicide/deploy-fire chargers, and fallback strike
groups for any ground combat unit no specialized squad selected.
"""

from dataclasses import dataclass
from typing import Final, final
lazy from collections.abc import Iterator

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Aim, Country, Factory, Firepower, Kind, Role, Unit
from mentara.mentalai.families._base import (
    COMBAT_ROLES,
    OFF_GROUND_ROLES,
    RESERVED_ROLES,
    TOP_TIER,
    Order,
    PlanContext,
    Series,
    alone,
    from_tier,
    joined,
    on_call,
    roster,
    unlocked_by,
)
from mentara.mentalai.model import Condition, Crew, Doctrine, Gate, Member, Squad
from mentara.mentalai.slots import (
    ANTI_AIR,
    COMBAT_HERO,
    INFANTRY_HERO,
    RIFLE_INFANTRY,
    SABOTEUR,
    SCREEN,
    VANGUARD,
    Seats,
    fill_seats,
)

__all__ = [
    "charges",
    "deployers",
    "heroes",
    "leftovers",
    "mounted_carriers",
    "saboteurs",
]


_HERO_ESCORT: Final[Seats] = (
    (COMBAT_HERO, 1),
    (VANGUARD, 2),
    (SCREEN, 2),
    (ANTI_AIR, 1),
)
_DEPLOYER_RANK: Final[int] = 2


def heroes(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Hero-led assault escorts and Construction Yard decapitations."""
    casts = country.front_casts
    for index, (unit, tier) in enumerate(
        roster(ctx, country, _is_fighting_hero), start=1
    ):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        if unit.has(Role.AIRBORNE):
            crew: Crew | None = alone(unit, 1)
        else:
            others = (u for u in ctx.fielded(country, tier) if not u.has(Role.HERO))
            crew = fill_seats(
                _HERO_ESCORT, (unit, *others), tier, required=(COMBAT_HERO,)
            )
        if crew is None:
            continue
        script = (
            tactics.yard_decapitation(casts)
            if unit.aim is Aim.BUILDINGS
            else tactics.direct_assault(casts)
        )
        squad = Squad(
            Series.HERO.at(index),
            f"Hero {unit.id}",
            crew,
            script,
            Doctrine.ASSAULT,
            teams_max=1,
        )
        yield from on_call(squad, gate, 40)


def _is_fighting_hero(unit: Unit) -> bool:
    return unit.has(Role.HERO) and bool(unit.roles & COMBAT_ROLES)


def deployers(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Forward base-gate unpackers and home defence emplacements."""
    forward = tactics.forward_deployment()
    home = tactics.home_emplacement()
    for index, (unit, tier) in enumerate(
        roster(ctx, country, _is_ground_deployer), start=1
    ):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        escort = fill_seats(((SCREEN, 2),), ctx.fielded(country, tier), tier) or ()
        count = 1 if unit.has(Role.HERO) else 2
        squad = Squad(
            Series.DEPLOYER.at(index),
            f"Forward {unit.id}",
            joined((Member(count, unit, _DEPLOYER_RANK),), escort),
            forward,
            Doctrine.ASSAULT,
        )
        yield from on_call(squad, gate, 25)
        squad = Squad(
            Series.EMPLACEMENT.at(index),
            f"Emplace {unit.id}",
            alone(unit, count),
            home,
            Doctrine.HOLD,
            teams_max=1,
        )
        yield from on_call(squad, gate, 10)


def _is_ground_deployer(unit: Unit) -> bool:
    return unit.has(Role.DEPLOYER) and not unit.roles & OFF_GROUND_ROLES


def saboteurs(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """IvanBomb planters dispatched against their bomb's quarry."""
    for index, (unit, tier) in enumerate(roster(ctx, country, SABOTEUR.fits), start=1):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        squad = Squad(
            Series.SABOTEUR.at(index),
            f"Bombers {unit.id}",
            alone(unit, 3),
            tactics.sabotage_raid(unit.aim),
            Doctrine.RAID,
        )
        yield from on_call(squad, gate, 20)


_CARRIERS_PER_SQUAD: Final[int] = 4
_RIDERS_PER_CARRIER_MAX: Final[int] = 2
_RIDER_AIMS: Final[tuple[Aim, ...]] = (Aim.VEHICLES, Aim.INFANTRY, Aim.BUILDINGS)
_MAIN_MOUNT_WEIGHT: Final[int] = 20
_ALT_MOUNT_WEIGHT: Final[int] = 12
_MIXED_MOUNT_WEIGHT: Final[int] = 12
_HERO_MOUNT_WEIGHT: Final[int] = 10
_MOUNT_STEP: Final[int] = 10
_MOUNTS_MAX: Final[int] = 9


def mounted_carriers(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Gunner IFVs, open-topped carriers and mechanised APCs."""
    casts = country.front_casts
    aboard = tactics.mounted_assault(casts)
    on_foot = tactics.mechanised_assault(casts)
    for index, (unit, tier) in enumerate(
        roster(ctx, country, _is_armed_carrier), start=1
    ):
        stays = bool(unit.roles & {Role.GUNNER, Role.OPEN_TOPPED})
        mounts = tuple(_carrier_mounts(ctx, country, unit, tier))[:_MOUNTS_MAX]
        for place, mount in enumerate(mounts, start=1):
            crew = (
                Member(_CARRIERS_PER_SQUAD, unit, VANGUARD.rank),
                *(Member(count, rider, rank) for count, rider, rank in mount.riders),
            )
            gate = unlocked_by(country, crew)
            if gate is None:
                continue
            squad = Squad(
                Series.CARRIER.at(_MOUNT_STEP * index + place),
                f"Mounted {unit.id} {mount.label}",
                crew,
                aboard if stays else on_foot,
                Doctrine.ASSAULT,
                teams_max=mount.teams_max,
            )
            yield from on_call(squad, gate, mount.weight)


def _is_armed_carrier(unit: Unit) -> bool:
    excluded = OFF_GROUND_ROLES | {Role.HARVESTER, Role.MCV, Role.HERO}
    return (
        unit.kind is Kind.VEHICLE
        and unit.has(Role.TRANSPORT)
        and bool(unit.roles & COMBAT_ROLES)
        and unit.size_limit > 0
        and not unit.roles & excluded
    )


def _aboard_firepower(carrier: Unit, rider: Unit) -> Firepower:
    if carrier.has(Role.GUNNER):
        return carrier.mounts.get(rider.seat_mode) or carrier.firepower
    return rider.ranged if carrier.has(Role.OPEN_TOPPED) else rider.firepower


def _seat_room(carrier: Unit, rider: Unit) -> int:
    return min(carrier.passengers // max(rider.size, 1), _RIDERS_PER_CARRIER_MAX)


@final
@dataclass(frozen=True, slots=True)
class _CarrierMount:
    """Seated passenger mix and trigger weight for one carrier squad."""

    riders: tuple[tuple[int, Unit, int], ...]
    weight: int
    teams_max: int = 2

    @property
    def label(self) -> str:
        return "+".join(unit.id for _, unit, _ in self.riders)


def _carrier_mounts(
    ctx: PlanContext, country: Country, carrier: Unit, tier: int
) -> Iterator[_CarrierMount]:
    fits = [
        u for u in ctx.fielded(country, TOP_TIER) if 0 < u.size <= carrier.size_limit
    ]
    crews: list[Unit] = []
    for at in range(tier, TOP_TIER + 1):
        fielded = {u.id for u in ctx.fielded(country, at)}
        riders = [u for u in fits if u.id in fielded and RIFLE_INFANTRY.fits(u)]
        for aim in _RIDER_AIMS:
            best = max(
                riders,
                key=lambda u: (
                    _aboard_firepower(carrier, u).damage_to(aim),
                    -u.cost,
                    u.id,
                ),
                default=None,
            )
            if (
                best is not None
                and best not in crews
                and _aboard_firepower(carrier, best).damage_to(aim) > 0
                and _seat_room(carrier, best) > 0
            ):
                crews.append(best)
    for place, rider in enumerate(crews):
        seats = _CARRIERS_PER_SQUAD * _seat_room(carrier, rider)
        weight = _ALT_MOUNT_WEIGHT if place else _MAIN_MOUNT_WEIGHT
        yield _CarrierMount(((seats, rider, SCREEN.rank),), weight)
    if not crews:
        return
    first = crews[0]
    if len(crews) > 1 and min(_seat_room(carrier, u) for u in crews[:2]) > 1:
        half = _CARRIERS_PER_SQUAD * _RIDERS_PER_CARRIER_MAX // 2
        pair = tuple((half, unit, SCREEN.rank) for unit in crews[:2])
        yield _CarrierMount(pair, _MIXED_MOUNT_WEIGHT)
    heroes_pool = [
        u for u in fits if INFANTRY_HERO.fits(u) and _seat_room(carrier, u) > 0
    ]
    hero = max(
        heroes_pool,
        key=lambda u: (
            sum(_aboard_firepower(carrier, u).damage_to(aim) for aim in Aim),
            u.id,
        ),
        default=None,
    )
    escort = _CARRIERS_PER_SQUAD * _seat_room(carrier, first) - 1
    if hero is not None and escort > 0:
        riders = ((1, hero, INFANTRY_HERO.rank), (escort, first, SCREEN.rank))
        yield _CarrierMount(riders, _HERO_MOUNT_WEIGHT, teams_max=1)


_CHARGE_BUDGET: Final[int] = 2800
_CHARGE_COUNTS: Final[tuple[int, int]] = (2, 8)


def charges(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Suicide and deploy-fire chargers, plus Iron Curtain charges."""
    curtain = country.curtain
    casts = tuple(group for group in country.front_casts if group != curtain)
    low, high = _CHARGE_COUNTS
    for index, (unit, tier) in enumerate(roster(ctx, country, _is_charger), start=1):
        naval = unit.has(Role.NAVAL)
        factory = Factory.SHIPYARD if naval else Factory.BARRACKS
        gate = from_tier(country, tier, factory=factory)
        if gate is None:
            continue
        crew = alone(unit, min(max(_CHARGE_BUDGET // max(unit.cost, 1), low), high))
        squad = Squad(
            Series.CHARGE.at(index),
            f"Charge {unit.id}",
            crew,
            tactics.suicide_charge(unit.aim, casts),
            Doctrine.BEELINE,
        )
        yield from on_call(squad, gate, 30)
        if curtain is None or naval or unit.kind is not Kind.VEHICLE:
            continue
        squad = Squad(
            Series.CURTAIN_CHARGE.at(index),
            f"Curtain {unit.id}",
            crew,
            tactics.curtain_charge(unit.aim, casts, curtain),
            Doctrine.BEELINE,
            teams_max=1,
        )
        yield from on_call(squad, Gate(Condition.IRON_CURTAIN_CHARGED), 120)


def _is_charger(unit: Unit) -> bool:
    return unit.has(Role.CHARGER) and not unit.has(Role.HERO)


def leftovers(
    ctx: PlanContext, country: Country, used: frozenset[str]
) -> Iterator[Order]:
    """Fallback strike groups for any unused ground fighter."""
    script = tactics.hunt_assault(country.front_casts)
    unused = (
        (unit, tier)
        for unit, tier in roster(ctx, country, _fights_on_ground)
        if unit.id not in used
    )
    for index, (unit, tier) in enumerate(unused, start=1):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        squad = Squad(
            Series.STRIKE_GROUP.at(index),
            f"Strike Group {unit.id}",
            alone(unit, 4),
            script,
            Doctrine.HUNT,
        )
        yield from on_call(squad, gate, 25)


def _fights_on_ground(unit: Unit) -> bool:
    return bool(unit.roles & COMBAT_ROLES) and not unit.roles & (
        RESERVED_ROLES | OFF_GROUND_ROLES
    )
