"""Naval fleets, per-warship flotillas and amphibious river raids."""

from dataclasses import dataclass
from typing import Final, final
lazy from collections.abc import Callable, Iterator

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Country, Factory, Role, Unit
from mentara.mentalai.families._base import (
    COMBAT_ROLES,
    RESERVED_ROLES,
    TOP_TIER,
    UPPER_TIERS,
    Combo,
    Order,
    PlanContext,
    Series,
    alone,
    answering,
    at_tier,
    from_tier,
    on_call,
    roster,
    variants_of,
)
from mentara.mentalai.model import Doctrine, Gate, Squad
from mentara.mentalai.slots import (
    AMPHIBIOUS_ANTI_AIR,
    AMPHIBIOUS_RAIDER,
    NAVAL_ANTI_AIR,
    NAVAL_ARTILLERY,
    NAVAL_HUNTER,
    NAVAL_VANGUARD,
    Seats,
    fill_seats,
)
lazy from mentara.mentalai.tactics import Script

__all__ = ["amphibious_raids", "fleets", "flotillas"]


@final
@dataclass(frozen=True, slots=True)
class _FleetSpec:
    """A combined or single-role warship formation."""

    series: Series
    name: str
    build_script: Callable[[], Script]
    seats: Seats
    weight: int
    hunts_ships: bool = False


_NAVY: Final[_FleetSpec] = _FleetSpec(
    Series.NAVY,
    "Navy",
    tactics.naval_line,
    ((NAVAL_VANGUARD, 3), (NAVAL_ARTILLERY, 2), (NAVAL_ANTI_AIR, 1)),
    80,
)
_SUB_HUNT: Final[_FleetSpec] = _FleetSpec(
    Series.SUB_HUNT,
    "Sub Hunt",
    tactics.naval_hunt,
    ((NAVAL_HUNTER, 4),),
    50,
    hunts_ships=True,
)
_BOMBARDMENT: Final[_FleetSpec] = _FleetSpec(
    Series.BOMBARDMENT,
    "Bombardment",
    tactics.naval_bombardment,
    ((NAVAL_ARTILLERY, 3), (NAVAL_ANTI_AIR, 1)),
    50,
)
_FLEETS: Final[tuple[_FleetSpec, ...]] = (_NAVY, _SUB_HUNT, _BOMBARDMENT)
_FLEET_TIERS: Final[tuple[int, ...]] = (1, TOP_TIER)
_PREY_STEP: Final[int] = 15

_AMPHIBIOUS_SEATS: Final[Seats] = ((AMPHIBIOUS_RAIDER, 4), (AMPHIBIOUS_ANTI_AIR, 1))
_RIVER_PINCER: Final[Combo] = Combo(
    Series.RIVER_PINCER,
    "River Pincer",
    Series.LINE,
    Series.AMPHIBIOUS,
    (0, 30, 40),
)


def _emit_naval(
    ctx: PlanContext, squad: Squad, gate: Gate, weight: int, *, hunts_ships: bool
) -> Iterator[Order]:
    if not hunts_ships:
        yield from on_call(squad, gate, weight)
        return
    gates = (
        (f"{squad.label} vs {shipyard}", Gate.enemy_owns(shipyard))
        for shipyard in ctx.shipyards
    )
    yield from answering(squad, gates, weight, step=_PREY_STEP)


def fleets(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Surface fleets, sub-hunter packs and coastal bombardments."""
    for spec in _FLEETS:
        script = spec.build_script()
        lead = spec.seats[0][0]
        for tier in _FLEET_TIERS:
            gate = from_tier(country, tier, factory=Factory.SHIPYARD)
            crew = fill_seats(
                spec.seats, ctx.fielded(country, tier), tier, required=(lead,)
            )
            if gate is None or crew is None:
                continue
            squad = Squad(
                spec.series.at(tier),
                f"{spec.name} T{tier}",
                crew,
                script,
                Doctrine.ASSAULT,
            )
            yield from _emit_naval(
                ctx, squad, gate, spec.weight, hunts_ships=spec.hunts_ships
            )


def _sails_to_fight(unit: Unit) -> bool:
    excluded = RESERVED_ROLES - {Role.TRANSPORT}
    return (
        unit.has(Role.NAVAL)
        and bool(unit.roles & COMBAT_ROLES)
        and not unit.roles & excluded
    )


def _fleet_for(ship: Unit) -> _FleetSpec:
    if NAVAL_ARTILLERY.fits(ship):
        return _BOMBARDMENT
    return _NAVY if ship.firepower.building > 0 else _SUB_HUNT


def flotillas(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Per-warship flotillas for line, bombardment or sub-hunt."""
    for index, (unit, tier) in enumerate(
        roster(ctx, country, _sails_to_fight), start=1
    ):
        gate = from_tier(country, tier, factory=Factory.SHIPYARD)
        if gate is None:
            continue
        spec = _fleet_for(unit)
        squad = Squad(
            Series.FLOTILLA.at(index),
            f"Flotilla {unit.id}",
            alone(unit, 3),
            spec.build_script(),
            Doctrine.ASSAULT,
        )
        yield from _emit_naval(ctx, squad, gate, 40, hunts_ships=spec.hunts_ships)


def amphibious_raids(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Amphibious flanking raids and synchronized river pincers."""
    script = tactics.amphibious_raid(country.front_casts)
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        units = ctx.fielded(country, tier)
        variants = tuple(
            variants_of(_AMPHIBIOUS_SEATS, units, tier, required=(AMPHIBIOUS_RAIDER,))
        )
        if not variants:
            continue
        for variant in variants:
            squad = Squad(
                variant.number(Series.AMPHIBIOUS),
                variant.label("Amphibious Raid"),
                variant.crew,
                script,
                Doctrine.FLANK,
            )
            yield from on_call(squad, gate, variant.weight(35))
        yield from _RIVER_PINCER.calls(tier, gate)
