"""Specialist formations: psychics, infantry companies and escorts."""

from typing import Final
lazy from collections.abc import Iterator

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Country, Kind, Role, Unit
from mentara.mentalai.families._base import (
    OFF_GROUND_ROLES,
    RESERVED_ROLES,
    TIERS,
    UPPER_TIERS,
    Order,
    PlanContext,
    Series,
    alone,
    at_tier,
    from_tier,
    joined,
    on_call,
    roster,
    variants_of,
)
from mentara.mentalai.model import Doctrine, Member, Squad
from mentara.mentalai.slots import (
    ANTI_AIR,
    DETECTOR,
    DISABLER,
    FIELD_SUPPORT,
    MEDIC,
    MIND_CONTROLLER,
    SCREEN,
    TANK_HUNTER,
    VANGUARD,
    Seats,
    fill_seats,
)

__all__ = ["companies", "effect_escorts", "psychics", "support_columns"]

_PSYCHIC_BUDGET: Final[int] = 4500
_PSYCHIC_COUNTS: Final[tuple[int, int]] = (2, 4)
_PSYCHIC_ESCORT: Final[Seats] = ((SCREEN, 2), (ANTI_AIR, 1))


def psychics(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Mind-controller assaults and base-defence psychic posts."""
    assault = tactics.psychic_assault(country.front_casts)
    post = tactics.psychic_post()
    low, high = _PSYCHIC_COUNTS
    for index, (unit, tier) in enumerate(
        roster(ctx, country, MIND_CONTROLLER.fits), start=1
    ):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        count = min(max(_PSYCHIC_BUDGET // max(unit.cost, 1), low), high)
        escort = fill_seats(_PSYCHIC_ESCORT, ctx.fielded(country, tier), tier) or ()
        squad = Squad(
            Series.PSYCHIC.at(index),
            f"Psychic {unit.id}",
            joined((Member(count, unit, MIND_CONTROLLER.rank),), escort),
            assault,
            Doctrine.ASSAULT,
        )
        yield from on_call(squad, gate, 30)
        squad = Squad(
            Series.PSYCHIC_POST.at(index),
            f"Psychic Post {unit.id}",
            alone(unit, low),
            post,
            Doctrine.WATCH,
            teams_max=1,
        )
        yield from on_call(squad, gate, 15)


_COMPANY_SEATS: Final[Seats] = (
    (SCREEN, 4),
    (TANK_HUNTER, 3),
    (ANTI_AIR, 1),
    (MEDIC, 1),
)
_COMPANY_WEIGHT: Final[int] = 30


def companies(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Barracks-only infantry companies hunting enemy field forces."""
    script = tactics.hunt_assault(country.front_casts)
    for tier in TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        infantry = tuple(
            u for u in ctx.fielded(country, tier) if u.kind is Kind.INFANTRY
        )
        for variant in variants_of(_COMPANY_SEATS, infantry, tier, required=(SCREEN,)):
            squad = Squad(
                variant.number(Series.COMPANY),
                variant.label("Company"),
                variant.crew,
                script,
                Doctrine.HUNT,
            )
            yield from on_call(squad, gate, variant.weight(_COMPANY_WEIGHT))


_SPECIALISTS_COUNT: Final[int] = 2
_SPECIALIST_ARMOR: Final[Seats] = ((VANGUARD, 4), (ANTI_AIR, 1))


def effect_escorts(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Pair each unarmed ground effect unit with vanguard tanks."""
    script = tactics.direct_assault(country.front_casts)
    for index, (unit, tier) in enumerate(
        roster(ctx, country, _is_unarmed_effect_unit), start=1
    ):
        gate = from_tier(country, tier)
        armour = fill_seats(
            _SPECIALIST_ARMOR, ctx.fielded(country, tier), tier, required=(VANGUARD,)
        )
        if gate is None or armour is None:
            continue
        squad = Squad(
            Series.SPECIALIST.at(index),
            f"Support {unit.id}",
            joined(armour, (Member(_SPECIALISTS_COUNT, unit, DISABLER.rank),)),
            script,
            Doctrine.ASSAULT,
        )
        yield from on_call(squad, gate, 20)


def _is_unarmed_effect_unit(unit: Unit) -> bool:
    excluded = RESERVED_ROLES | OFF_GROUND_ROLES | {Role.ARMED, Role.HEALER}
    return unit.has(Role.EFFECT) and not unit.roles & excluded and DISABLER.fits(unit)


_ESCORT_SEATS: Final[Seats] = (
    (ANTI_AIR, 2),
    (FIELD_SUPPORT, 2),
    (DETECTOR, 1),
    (SCREEN, 2),
)


def support_columns(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Support columns following and covering forward vanguard tanks."""
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        units = ctx.fielded(country, tier)
        crew = fill_seats(_ESCORT_SEATS, units, tier, required=(ANTI_AIR,))
        vanguards = tuple(u.id for u in units if VANGUARD.fits(u))
        if gate is None or crew is None or not vanguards:
            continue
        front_list = ctx.target_list(vanguards)
        squad = Squad(
            Series.ESCORT.at(tier),
            f"Support Column T{tier}",
            crew,
            tactics.support_escort(front_list),
            Doctrine.ESCORT,
            teams_max=1,
        )
        yield from on_call(squad, gate, 25)
