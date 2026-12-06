"""Engineers, garrisons, bunkers, vehicle hijackers and espionage."""

from dataclasses import dataclass
from typing import Final, final
lazy from collections.abc import Iterator, Mapping

from mentara.mentalai import tactics
from mentara.mentalai.families._base import (
    TOP_TIER,
    Order,
    PlanContext,
    Series,
    answering,
    on_call,
    unlocked_by,
    when_owned,
)
from mentara.mentalai.model import Condition, Conduct, Doctrine, Gate, Squad
from mentara.mentalai.slots import (
    ENGINEER,
    HIJACKER,
    INFILTRATOR,
    OCCUPIER,
    RIFLE_INFANTRY,
    VANGUARD,
    Seats,
    fill_seats,
)
from mentara.mentalai.tactics import Script, Target
lazy from mentara.mentalai.catalog import Country

__all__ = ["engineering", "espionage", "garrisons"]


def engineering(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Neutral tech capture and broken bridge repair."""
    catalog = ctx.catalog
    errands = (
        _EngineerErrand(
            Series.CAPTURE,
            tactics.tech_capture(),
            engineers=2,
            buildings=catalog.tech_buildings,
            weight=25,
            teams_max=2,
        ),
        _EngineerErrand(
            Series.BRIDGE,
            tactics.bridge_repair(),
            engineers=1,
            buildings=catalog.bridge_huts,
            weight=15,
            teams_max=1,
        ),
    )
    tier_1 = ctx.fielded(country, 1)
    for errand in errands:
        crew = fill_seats(((ENGINEER, errand.engineers),), tier_1, 1)
        if crew is None:
            continue
        name = errand.script.name
        squad = Squad(
            errand.series.at(),
            name,
            crew,
            errand.script,
            Doctrine.BEELINE,
            teams_max=errand.teams_max,
        )
        gates = (
            (f"{name} {building}", Gate.neutral_owns(building))
            for building in errand.buildings
        )
        yield from answering(squad, gates, errand.weight)


@final
@dataclass(frozen=True, slots=True)
class _EngineerErrand:
    """Neutral-structure job carried out by engineers."""

    series: Series
    script: Script
    engineers: int
    buildings: tuple[str, ...]
    weight: int
    teams_max: int


def garrisons(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Civilian garrisons, home bunkers, bio reactors and hijackers."""
    posts = (
        _StructurePost(
            Series.GARRISON,
            tactics.civilian_garrison(),
            ((OCCUPIER, 5),),
            Gate(Condition.ALWAYS),
            20,
        ),
        _StructurePost(
            Series.BATTLE_BUNKER,
            tactics.battle_bunker_garrison(),
            ((OCCUPIER, 4),),
            when_owned(country.battle_bunker),
            25,
            Doctrine.HOLD,
        ),
        _StructurePost(
            Series.TANK_BUNKER,
            tactics.tank_bunker_garrison(),
            ((VANGUARD, 2),),
            when_owned(country.tank_bunker),
            25,
            Doctrine.HOLD,
        ),
        _StructurePost(
            Series.BIO_REACTOR,
            tactics.bio_reactor_garrison(),
            ((RIFLE_INFANTRY, 5),),
            when_owned(country.absorber),
            20,
            Doctrine.HOLD,
        ),
    )
    tier_1 = ctx.fielded(country, 1)
    for post in posts:
        crew = fill_seats(post.seats, tier_1, 1)
        if post.gate is None or crew is None:
            continue
        squad = Squad(
            post.series.at(),
            post.script.name,
            crew,
            post.script,
            post.doctrine,
            teams_max=1,
        )
        yield from on_call(squad, post.gate, post.weight)
    yield from _hijackers(ctx, country)


@final
@dataclass(frozen=True, slots=True)
class _StructurePost:
    """Structure-entry squad specification."""

    series: Series
    script: Script
    seats: Seats
    gate: Gate | None
    weight: int
    doctrine: Conduct = Doctrine.BEELINE


def _hijackers(ctx: PlanContext, country: Country) -> Iterator[Order]:
    crew = fill_seats(((HIJACKER, 3),), ctx.fielded(country, TOP_TIER), TOP_TIER)
    gate = None if crew is None else unlocked_by(country, crew)
    if crew is None or gate is None:
        return
    squad = Squad(
        Series.HIJACK.at(),
        "Hijack",
        crew,
        tactics.vehicle_hijack(),
        Doctrine.BEELINE,
        teams_max=1,
    )
    yield from on_call(squad, gate, 15)


_SPY_TARGETS: Final[Mapping[Target, str]] = frozendict(
    {
        Target.POWER: "Power",
        Target.RADAR: "Radar",
        Target.VEHICLE_FACTORY: "War Factory",
        Target.BARRACKS: "Barracks",
        Target.REFINERY: "Refinery",
        Target.SUPERWEAPON: "Superweapon",
        Target.TECH_LAB: "Tech Lab",
    }
)


def espionage(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Infiltrators dispatched against seven enemy building classes."""
    crew = fill_seats(((INFILTRATOR, 1),), ctx.fielded(country, TOP_TIER), TOP_TIER)
    gate = None if crew is None else unlocked_by(country, crew)
    if crew is None or gate is None:
        return
    for index, (target, name) in enumerate(_SPY_TARGETS.items(), start=1):
        script = tactics.building_infiltration(target, name)
        squad = Squad(
            Series.SPY.at(index),
            script.name,
            crew,
            script,
            Doctrine.BEELINE,
            teams_max=1,
        )
        yield from on_call(squad, gate, 6)
