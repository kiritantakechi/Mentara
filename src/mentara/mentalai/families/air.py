"""Air strikes, interceptors and per-aircraft combat sorties."""

from dataclasses import dataclass, replace
from typing import Final, final
lazy from collections.abc import Callable, Iterator

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Aim, Country, Role, Unit
from mentara.mentalai.families._base import (
    COMBAT_ROLES,
    RESERVED_ROLES,
    UPPER_TIERS,
    Order,
    PlanContext,
    Series,
    alone,
    answering,
    at_tier,
    from_tier,
    on_call,
    roster,
    squadron,
)
from mentara.mentalai.model import Conduct, Crew, Doctrine, Gate, Squad
from mentara.mentalai.slots import (
    AIR_DISABLER,
    AIR_INTERCEPTOR,
    AIR_STRIKER,
    Seats,
    fill_seats,
)
lazy from mentara.mentalai.tactics import Script

__all__ = ["air_strikes", "interceptors", "sorties"]

_STRIKE_SEATS: Final[Seats] = ((AIR_STRIKER, 4), (AIR_DISABLER, 1))
_PAIR_SIZE: Final[int] = 2


def air_strikes(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Tiered strike flights pairing attack and effect aircraft."""
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        crew = fill_seats(
            _STRIKE_SEATS, ctx.fielded(country, tier), tier, required=(AIR_STRIKER,)
        )
        if gate is None or crew is None:
            continue
        lead = crew[0].unit
        teams_max = 3
        if lead.has(Role.DOCKED):
            share = country.docks // len(UPPER_TIERS)
            if share <= 0:
                continue
            crew = tuple(replace(m, count=min(m.count, share)) for m in crew)
            teams_max = 1
        squad = Squad(
            Series.AIR_STRIKE.at(tier),
            f"Air Strike T{tier}",
            crew,
            tactics.air_strike(lead.aim),
            Doctrine.SORTIE,
            teams_max=teams_max,
        )
        yield from on_call(squad, gate, 50)


def interceptors(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Air-superiority flights answering enemy air unlockers."""
    crew = fill_seats(((AIR_INTERCEPTOR, 1),), ctx.fielded(country, 2), 2)
    if crew is None:
        return
    script = tactics.air_intercept()
    squad = Squad(
        Series.INTERCEPT.at(),
        script.name,
        squadron(crew[0].unit),
        script,
        Doctrine.SORTIE,
        teams_max=1,
    )
    gates = (
        (f"Intercept vs {building}", Gate.enemy_owns(building))
        for building in ctx.air_unlockers
    )
    yield from answering(squad, gates, 40)


def _pair(craft: Unit) -> Crew:
    return alone(craft, _PAIR_SIZE)


@final
@dataclass(frozen=True, slots=True)
class _SortieSpec:
    """Mission profile flown by each aircraft whose hull suits it."""

    series: Series
    name: str
    fits: Callable[[Unit], bool]
    build_crew: Callable[[Unit], Crew]
    build_script: Callable[[Unit], Script]
    doctrine: Conduct
    weight: int
    teams: int = 1


_SORTIES: Final[tuple[_SortieSpec, ...]] = (
    _SortieSpec(
        Series.SQUADRON,
        "Squadron",
        lambda u: bool(u.roles & COMBAT_ROLES),
        squadron,
        lambda u: tactics.air_strike(u.aim),
        Doctrine.SORTIE,
        30,
        teams=2,
    ),
    _SortieSpec(
        Series.MINER_HUNT,
        "Miner Hunt",
        lambda u: (
            not u.has(Role.DOCKED)
            and u.has(Role.ARMED)
            and u.aim is Aim.VEHICLES
            and u.firepower.vehicle > 0
        ),
        squadron,
        lambda _u: tactics.miner_hunt(),
        Doctrine.SORTIE,
        20,
    ),
    _SortieSpec(
        Series.AIR_SUPPORT,
        "Air Support",
        lambda u: not u.has(Role.DOCKED) and u.has(Role.ARMED),
        _pair,
        lambda _u: tactics.air_support(),
        Doctrine.AIR_ALERT,
        25,
    ),
    _SortieSpec(
        Series.AIR_COVER,
        "Air Cover",
        lambda u: not u.has(Role.DOCKED) and u.has(Role.ANTI_AIR),
        _pair,
        lambda _u: tactics.air_cover(),
        Doctrine.WATCH,
        15,
    ),
)


def sorties(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Per-aircraft squadrons, miner hunts, support and cover."""
    for index, (unit, tier) in enumerate(
        roster(ctx, country, _flies_to_fight), start=1
    ):
        gate = from_tier(country, tier)
        if gate is None:
            continue
        for spec in _SORTIES:
            if not spec.fits(unit):
                continue
            squad = Squad(
                spec.series.at(index),
                f"{spec.name} {unit.id}",
                spec.build_crew(unit),
                spec.build_script(unit),
                spec.doctrine,
                teams_max=1 if unit.has(Role.DOCKED) else spec.teams,
            )
            yield from on_call(squad, gate, spec.weight)


def _flies_to_fight(unit: Unit) -> bool:
    if not unit.has(Role.AIRBORNE) or unit.roles & (RESERVED_ROLES | {Role.NAVAL}):
        return False
    return bool(unit.roles & (COMBAT_ROLES | {Role.ANTI_AIR}))
