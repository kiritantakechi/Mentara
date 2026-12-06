"""Cross-domain transport drops, landings, tunnel and temporal strikes.

Unifies land, air, sea and subterranean transport insertions under one
capacity-checked crew builder, alongside hovercraft beach landings,
armed subterranean ambushes and teleporter/temporal blink strikes.
"""

from dataclasses import dataclass, replace
from typing import Final, final
lazy from collections.abc import Callable, Iterator, Mapping

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Country, Factory, Unit
from mentara.mentalai.families._base import (
    TIERS,
    TOP_TIER,
    Order,
    PlanContext,
    Series,
    alone,
    at_tier,
    from_tier,
    on_call,
    roster,
    unlocked_by,
)
from mentara.mentalai.model import Crew, Doctrine, Gate, Member, Squad
from mentara.mentalai.slots import (
    AIR_TRANSPORT,
    ANTI_AIR,
    ENGINEER,
    LAND_TRANSPORT,
    SABOTEUR,
    SCREEN,
    SEA_TRANSPORT,
    STORM_INFANTRY,
    TEMPORAL_STRIKER,
    TUNNEL_STRIKER,
    TUNNEL_TRANSPORT,
    VANGUARD,
    WRECKER_HERO,
    Seats,
    Slot,
    fill_seats,
)
from mentara.mentalai.tactics import Script, Target

__all__ = ["drops", "landings", "temporal_strikes", "tunnel_strikes"]


@final
@dataclass(frozen=True, slots=True)
class _Route:
    """How a transport gets there.

    Attributes:
        carrier: The slot its transport fills.
        step: A payload's squads by this route are numbered this far
            past its squads by land.
    """

    carrier: Slot
    step: int


_LAND: Final[_Route] = _Route(LAND_TRANSPORT, 0)
_AIR: Final[_Route] = _Route(AIR_TRANSPORT, 10)
_SEA: Final[_Route] = _Route(SEA_TRANSPORT, 5)
_TUNNEL: Final[_Route] = _Route(TUNNEL_TRANSPORT, 0)
# In the order a surface payload names them.
_SURFACE_ROUTES: Final[tuple[_Route, ...]] = (_LAND, _AIR, _SEA)
# A hero's drop has a squad per superweapon building, and so a series
# per route.
_HERO_DROPS: Final[tuple[tuple[_Route, Series, str], ...]] = (
    (_LAND, Series.HERO_DROP, "Hero Drop"),
    (_AIR, Series.HERO_AIR_DROP, "Hero Air Drop"),
    (_SEA, Series.HERO_SEA_DROP, "Hero Sea Drop"),
)

_DROP_TARGETS: Final[Mapping[Target, str]] = frozendict(
    {
        Target.POWER: "Power",
        Target.FACTORIES: "Factory",
        Target.CONSTRUCTION_YARD: "Yard",
    }
)


@final
@dataclass(frozen=True, slots=True)
class _DropPayload:
    """Passenger slot, seat bounds, targets and script builder."""

    series: Series
    route_names: tuple[str, ...]
    rider: Slot
    seats: tuple[int, int]
    place: int
    build_script: Callable[[Target, str], Script]
    targets: Mapping[Target, str]
    weight: int


_SURFACE_PAYLOADS: Final[tuple[_DropPayload, ...]] = (
    _DropPayload(
        Series.DROP,
        ("Engineer Drop", "Air Drop", "Sea Drop"),
        ENGINEER,
        (2, 2),
        0,
        tactics.transport_drop,
        _DROP_TARGETS,
        10,
    ),
    _DropPayload(
        Series.DROP,
        ("Sabotage", "Air Sabotage", "Sea Sabotage"),
        SABOTEUR,
        (1, 3),
        20,
        tactics.transport_rush,
        frozendict({Target.POWER: "Power", Target.FACTORIES: "Factory"}),
        12,
    ),
    _DropPayload(
        Series.DROP,
        ("Rush", "Air Assault", "Sea Assault"),
        STORM_INFANTRY,
        (3, 6),
        40,
        tactics.transport_rush,
        _DROP_TARGETS,
        15,
    ),
)

_TUNNEL_PAYLOADS: Final[tuple[_DropPayload, ...]] = (
    _DropPayload(
        Series.TUNNEL_DROP,
        ("Tunnel Capture",),
        ENGINEER,
        (2, 2),
        0,
        tactics.transport_drop,
        frozendict(
            {
                Target.TECH_LAB: "Tech Lab",
                Target.SUPERWEAPON: "Superweapon",
                Target.CONSTRUCTION_YARD: "Yard",
            }
        ),
        14,
    ),
    _DropPayload(
        Series.TUNNEL_DROP,
        ("Tunnel Sabotage",),
        SABOTEUR,
        (1, 3),
        10,
        tactics.tunnel_rush,
        frozendict(
            {
                Target.POWER: "Power",
                Target.FACTORIES: "Factory",
                Target.SUPERWEAPON: "Superweapon",
            }
        ),
        16,
    ),
    _DropPayload(
        Series.TUNNEL_DROP,
        ("Tunnel Rush",),
        STORM_INFANTRY,
        (3, 5),
        20,
        tactics.tunnel_rush,
        _DROP_TARGETS,
        20,
    ),
)


def drops(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Engineers, saboteurs, stormers and heroes by land, air, sea."""
    units = ctx.fielded(country, TOP_TIER)
    for payload in _SURFACE_PAYLOADS:
        for route, label in zip(_SURFACE_ROUTES, payload.route_names, strict=True):
            yield from _emit_drops(country, units, payload, route, label)
    for route, series, label in _HERO_DROPS:
        yield from _hero_drops(ctx, units, route, series, label)


def _hero_drops(
    ctx: PlanContext,
    units: tuple[Unit, ...],
    route: _Route,
    series: Series,
    label: str,
) -> Iterator[Order]:
    crew = _drop_crew(units, WRECKER_HERO, (1, 1), route.carrier)
    if crew is None:
        return
    for place, building in enumerate(ctx.superweapon_buildings, start=1):
        index = ctx.catalog.building_index(building)
        squad = Squad(
            series.at(place),
            f"{label} vs {building}",
            crew,
            tactics.hero_drop(building, index),
            Doctrine.DROP,
            teams_max=1,
        )
        yield from on_call(squad, Gate.enemy_owns(building), 50)


_LANDING_SEATS: Final[Seats] = ((VANGUARD, 3), (SCREEN, 2), (ANTI_AIR, 1))
_LANDING_TARGETS: Final[Mapping[Target, str]] = frozendict(
    {Target.POWER: "Power", Target.FACTORIES: "Factory"}
)
_LANDING_STEP: Final[int] = 10


def landings(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Hovercraft amphibious landings behind the enemy base."""
    casts = country.front_casts
    for tier in TIERS:
        gate = at_tier(country, tier)
        crew = None if gate is None else _landing_party(ctx, country, tier)
        if gate is None or crew is None:
            continue
        for place, (target, name) in enumerate(_LANDING_TARGETS.items()):
            script = tactics.sea_landing(target, name, casts)
            squad = Squad(
                Series.LANDING.at(_LANDING_STEP * place + tier),
                f"{script.name} T{tier}",
                crew,
                script,
                Doctrine.LANDING,
                teams_max=1,
            )
            yield from on_call(squad, gate, 30)


def _landing_party(ctx: PlanContext, country: Country, tier: int) -> Crew | None:
    units = ctx.fielded(country, tier)
    boats = fill_seats(((SEA_TRANSPORT, 1),), units, tier)
    if boats is None:
        return None
    boat = boats[0].unit
    fits = (u for u in units if 0 < u.size <= boat.size_limit)
    party = fill_seats(_LANDING_SEATS, fits, tier, required=(VANGUARD,))
    if party is None:
        return None
    room = boat.passengers
    aboard: list[Member] = []
    for member in party:
        count = min(member.count, room // member.unit.size)
        if count:
            room -= count * member.unit.size
            aboard.append(replace(member, count=count))
    return tuple(sorted((*boats, *aboard), key=lambda member: -member.rank))


_COSTLY_TEMPORAL: Final[int] = 1200
_ELITE_TEMPORAL_COUNT: Final[int] = 3
_SWARM_TEMPORAL_COUNT: Final[int] = 4


def tunnel_strikes(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Underground drill insertions and armed subterranean ambushes."""
    units = ctx.fielded(country, TOP_TIER)
    for payload in _TUNNEL_PAYLOADS:
        yield from _emit_drops(country, units, payload, _TUNNEL, payload.route_names[0])
    script = tactics.blitz_raid()
    for index, (unit, tier) in enumerate(
        roster(ctx, country, TUNNEL_STRIKER.fits), start=1
    ):
        gate = from_tier(country, tier, factory=Factory.WAR_FACTORY)
        if gate is None:
            continue
        squad = Squad(
            Series.TUNNEL_AMBUSH.at(index),
            f"Tunnel Ambush {unit.id}",
            alone(unit, 4),
            script,
            Doctrine.RAID,
        )
        yield from on_call(squad, gate, 25)


def _emit_drops(
    country: Country,
    units: tuple[Unit, ...],
    payload: _DropPayload,
    route: _Route,
    label: str,
) -> Iterator[Order]:
    crew = _drop_crew(units, payload.rider, payload.seats, route.carrier)
    gate = None if crew is None else unlocked_by(country, crew, floor=2)
    if crew is None or gate is None:
        return
    base = payload.place + route.step
    for index, (target, target_name) in enumerate(payload.targets.items(), start=1):
        squad = Squad(
            payload.series.at(base + index),
            f"{label} vs {target_name}",
            crew,
            payload.build_script(target, target_name),
            Doctrine.DROP,
            teams_max=1,
        )
        yield from on_call(squad, gate, payload.weight)


def _drop_crew(
    units: tuple[Unit, ...],
    rider: Slot,
    seats: tuple[int, int],
    carrier_slot: Slot,
) -> Crew | None:
    riders = fill_seats(((rider, 1),), units, TOP_TIER)
    if riders is None:
        return None
    aboard = riders[0]
    fewest, most = seats

    def room(unit: Unit) -> int:
        return unit.passengers // max(aboard.unit.size, 1)

    eligible = tuple(
        u for u in units if u.size_limit >= aboard.unit.size and room(u) >= fewest
    )
    transport = fill_seats(((carrier_slot, 1),), eligible, TOP_TIER)
    if transport is None:
        return None
    count = min(most, room(transport[0].unit))
    crew = (*transport, replace(aboard, count=count))
    return tuple(sorted(crew, key=lambda member: -member.rank))


def temporal_strikes(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Teleporters and temporal erasers blinking onto enemy tech."""
    script = tactics.temporal_strike(country.front_casts)
    for index, (unit, tier) in enumerate(
        roster(ctx, country, TEMPORAL_STRIKER.fits), start=1
    ):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        count = (
            _ELITE_TEMPORAL_COUNT
            if unit.cost >= _COSTLY_TEMPORAL
            else _SWARM_TEMPORAL_COUNT
        )
        squad = Squad(
            Series.TEMPORAL.at(index),
            f"Temporal Strike {unit.id}",
            alone(unit, count),
            script,
            Doctrine.FLANK,
            teams_max=1,
        )
        yield from on_call(squad, gate, 30)
