"""Base watches, building posts, counter-intel patrols and QRF."""

from typing import Final
lazy from collections.abc import Iterator, Mapping

from mentara.mentalai import tactics
from mentara.mentalai.families._base import (
    TIERS,
    Order,
    PlanContext,
    Series,
    answering,
    at_tier,
    from_tier,
    on_call,
    unlocked_by,
)
from mentara.mentalai.model import Doctrine, Gate, Squad
from mentara.mentalai.slots import (
    ANTI_AIR,
    DETECTOR,
    RAIDER,
    SCREEN,
    SENTRY,
    VANGUARD,
    Seats,
    fill_seats,
)
from mentara.mentalai.tactics import Target
lazy from mentara.mentalai.catalog import Country

__all__ = ["base_defense"]

_WATCH_SEATS: Final[Seats] = ((VANGUARD, 2), (SCREEN, 2), (ANTI_AIR, 2))
_POST_CLASSES: Final[Mapping[Target, str]] = frozendict(
    {
        Target.DEFENSES: "Defence",
        Target.FACTORIES: "Factory",
        Target.POWER: "Power",
    }
)
_POST_STEP: Final[int] = 10


def base_defense(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Watches, posts, patrols, guards and rapid-response QRFs."""
    yield from _base_watch(ctx, country)
    yield from _building_posts(ctx, country)
    yield from _base_patrol(ctx, country)
    yield from _sentry_patrol(ctx, country)
    yield from _miner_guard(ctx, country)
    yield from _tech_guard(ctx, country)
    yield from _sky_guard(ctx, country)
    yield from _rapid_response(ctx, country)


def _base_watch(ctx: PlanContext, country: Country) -> Iterator[Order]:
    script = tactics.base_watch(country.base_casts)
    for tier in TIERS:
        gate = at_tier(country, tier)
        crew = fill_seats(_WATCH_SEATS, ctx.fielded(country, tier), tier)
        if gate is None or crew is None:
            continue
        squad = Squad(
            Series.WATCH.at(tier),
            f"Base Watch T{tier}",
            crew,
            script,
            Doctrine.WATCH,
        )
        yield from on_call(squad, gate, 60)


def _building_posts(ctx: PlanContext, country: Country) -> Iterator[Order]:
    for tier in TIERS:
        gate = at_tier(country, tier)
        crew = fill_seats(_WATCH_SEATS, ctx.fielded(country, tier), tier)
        if gate is None or crew is None:
            continue
        for place, (target, name) in enumerate(_POST_CLASSES.items()):
            squad = Squad(
                Series.POST.at(_POST_STEP * place + tier),
                f"{name} Post T{tier}",
                crew,
                tactics.building_post(target, name),
                Doctrine.WATCH,
                teams_max=1,
            )
            yield from on_call(squad, gate, 30)


def _base_patrol(ctx: PlanContext, country: Country) -> Iterator[Order]:
    gate = from_tier(country, 2)
    crew = fill_seats(
        ((SCREEN, 2), (VANGUARD, 1), (ANTI_AIR, 1)), ctx.fielded(country, 2), 2
    )
    if gate is None or crew is None:
        return
    squad = Squad(
        Series.PATROL.at(),
        "Patrol",
        crew,
        tactics.base_patrol(),
        Doctrine.GUARD,
        teams_max=1,
    )
    yield from on_call(squad, gate, 15)


def _sentry_patrol(ctx: PlanContext, country: Country) -> Iterator[Order]:
    seats: Seats = ((SENTRY, 2), (DETECTOR, 1), (SCREEN, 1))
    crew = fill_seats(seats, ctx.fielded(country, 2), 2, required=(SENTRY,))
    gate = None if crew is None else unlocked_by(country, crew)
    if crew is None or gate is None:
        return
    script = tactics.sentry_patrol()
    squad = Squad(
        Series.SENTRY.at(),
        script.name,
        crew,
        script,
        Doctrine.GUARD,
        teams_max=1,
    )
    yield from on_call(squad, gate, 18)


def _miner_guard(ctx: PlanContext, country: Country) -> Iterator[Order]:
    gate = from_tier(country, 1)
    crew = fill_seats(
        ((VANGUARD, 1), (SCREEN, 2), (ANTI_AIR, 1)), ctx.fielded(country, 1), 1
    )
    if gate is None or crew is None:
        return
    script = tactics.miner_guard()
    squad = Squad(
        Series.MINER_GUARD.at(),
        script.name,
        crew,
        script,
        Doctrine.GUARD,
        teams_max=1,
    )
    yield from on_call(squad, gate, 20)


def _tech_guard(ctx: PlanContext, country: Country) -> Iterator[Order]:
    crew = fill_seats(((SCREEN, 2), (VANGUARD, 1)), ctx.fielded(country, 1), 1)
    if crew is None:
        return
    squad = Squad(
        Series.TECH_GUARD.at(),
        "Tech Guard",
        crew,
        tactics.tech_guard(),
        Doctrine.GUARD,
        teams_max=1,
    )
    gates = (
        (f"Tech Guard {building}", Gate.house_owns(building))
        for building in ctx.catalog.tech_buildings
    )
    yield from answering(squad, gates, 10)


def _sky_guard(ctx: PlanContext, country: Country) -> Iterator[Order]:
    seats: Seats = ((ANTI_AIR, 4), (SCREEN, 1))
    crew = fill_seats(seats, ctx.fielded(country, 2), 2, required=(ANTI_AIR,))
    if crew is None:
        return
    squad = Squad(
        Series.SKY_GUARD.at(),
        "Sky Guard",
        crew,
        tactics.sky_guard(),
        Doctrine.GUARD,
    )
    gates = (
        (f"Sky Guard vs {building}", Gate.enemy_owns(building))
        for building in ctx.air_unlockers
    )
    yield from answering(squad, gates, 40)


def _rapid_response(ctx: PlanContext, country: Country) -> Iterator[Order]:
    # Pure mobile combat vehicles: no walking infantry slows the QRF.
    script = tactics.rapid_response()
    for tier in TIERS:
        gate = at_tier(country, tier)
        crew = fill_seats(
            ((RAIDER, 4),), ctx.fielded(country, tier), tier, required=(RAIDER,)
        )
        if gate is None or crew is None:
            continue
        squad = Squad(
            Series.RAPID_RESPONSE.at(tier),
            f"Rapid Response T{tier}",
            crew,
            script,
            Doctrine.COUNTER,
            teams_max=1,
        )
        yield from on_call(squad, gate, 22)
