"""Combined-arms ground offensives and superweapon-backed assaults.

Covers standard lines (direct, flanking, army-hunting, grand lines),
Phobos `[AIScriptsList]` playbook lines, multi-factory armored surges,
stand-off sieges, anti-garrison urban sweeps, anti-turtle fortress
breakers, and offensive superweapon assaults (Chronosphere, Iron
Curtain and team-cast warhead buffs).
"""

from dataclasses import dataclass
from typing import Final, final
lazy from collections.abc import Callable, Iterator, Mapping

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Country, Factory, Kind, Unit
from mentara.mentalai.families._base import (
    RAID_PARTY,
    TIERS,
    TOP_TIER,
    UPPER_TIERS,
    ByTier,
    Combo,
    Order,
    PlanContext,
    Series,
    answering,
    at_tier,
    on_call,
    variants_of,
)
from mentara.mentalai.model import Condition, Conduct, Doctrine, Gate, Squad
from mentara.mentalai.slots import (
    ANTI_AIR,
    ARTILLERY,
    DETECTOR,
    DISABLER,
    EMP_BREAKER,
    FIELD_SUPPORT,
    INFANTRY_HERO,
    MIND_CONTROLLER,
    SCREEN,
    SIEGE,
    STRIKER,
    URBAN_CLEARER,
    VANGUARD,
    Seats,
    fill_seats,
)
from mentara.mentalai.tactics import Quarry, Script

__all__ = [
    "fortress_breakers",
    "lines",
    "playbooks",
    "sieges",
    "superweapon_assaults",
    "urban_sweeps",
]


@final
@dataclass(frozen=True, slots=True)
class _LineMode:
    """One tactical mode sharing the tier's combined-arms crew."""

    series: Series
    name: str
    build_script: Callable[[tuple[int, ...]], Script]
    doctrine: Conduct
    weights: ByTier


_DIRECT: Final[_LineMode] = _LineMode(
    Series.LINE, "Line", tactics.direct_assault, Doctrine.ASSAULT, (100, 120, 150)
)
_FLANKING: Final[_LineMode] = _LineMode(
    Series.FLANK, "Flank", tactics.flank_assault, Doctrine.FLANK, (50, 60, 80)
)
_HUNTING: Final[_LineMode] = _LineMode(
    Series.HUNT, "Hunt", tactics.hunt_assault, Doctrine.HUNT, (40, 50, 60)
)
_LINE_MODES: Final[tuple[_LineMode, ...]] = (_DIRECT, _FLANKING, _HUNTING)

_LINE_SEATS: Final[Mapping[int, Seats]] = frozendict(
    {
        1: ((VANGUARD, 4), (SCREEN, 3), (ANTI_AIR, 1), (DISABLER, 1), (DETECTOR, 1)),
        2: (
            (VANGUARD, 4),
            (ARTILLERY, 2),
            (SCREEN, 2),
            (ANTI_AIR, 2),
            (FIELD_SUPPORT, 1),
            (MIND_CONTROLLER, 2),
            (DISABLER, 1),
            (DETECTOR, 1),
        ),
        3: (
            (VANGUARD, 4),
            (ARTILLERY, 2),
            (INFANTRY_HERO, 1),
            (SCREEN, 2),
            (ANTI_AIR, 2),
            (FIELD_SUPPORT, 1),
            (MIND_CONTROLLER, 1),
            (DISABLER, 1),
        ),
    }
)
_LINE_COMBOS: Final[tuple[Combo, ...]] = (
    Combo(Series.LINE_AIR, "Line + Air", Series.LINE, Series.AIR_STRIKE, (0, 50, 60)),
    Combo(Series.PINCER, "Pincer", Series.LINE, Series.FLANK, (30, 40, 50)),
    Combo(
        Series.FEINT_STRIKE,
        "Feint and Strike",
        Series.LINE,
        Series.FEINT,
        (35, 35, 35),
    ),
)
_LINE_TEAMS_MAX: Final[int] = 3
_GRAND_MULTIPLIER: Final[int] = 2
_GRAND_WEIGHTS: Final[ByTier] = (0, 40, 60)


def lines(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Combined-arms lines: direct, flank, hunt and grand waves."""
    casts = country.front_casts
    for tier in TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        units = ctx.fielded(country, tier)
        variants = tuple(
            variants_of(_LINE_SEATS[tier], units, tier, required=(VANGUARD,))
        )
        if not variants:
            continue
        for mode in _LINE_MODES:
            script = mode.build_script(casts)
            for variant in variants:
                squad = Squad(
                    variant.number(mode.series),
                    variant.label(mode.name),
                    variant.crew,
                    script,
                    mode.doctrine,
                    teams_max=_LINE_TEAMS_MAX,
                )
                yield from on_call(squad, gate, variant.weight(mode.weights[tier - 1]))
        for combo in _LINE_COMBOS:
            yield from combo.calls(tier, gate)
        yield from _grand_line(units, tier, gate, casts)


def _grand_line(
    units: tuple[Unit, ...], tier: int, gate: Gate, casts: tuple[int, ...]
) -> Iterator[Order]:
    weight = _GRAND_WEIGHTS[tier - 1]
    seats = tuple(
        (slot, count * _GRAND_MULTIPLIER) for slot, count in _LINE_SEATS[tier]
    )
    crew = fill_seats(seats, units, tier, required=(VANGUARD,))
    if not weight or crew is None:
        return
    squad = Squad(
        Series.GRAND_LINE.at(tier),
        f"Grand Line T{tier}",
        crew,
        tactics.direct_assault(casts),
        Doctrine.ASSAULT,
        teams_max=1,
    )
    yield from on_call(squad, gate, weight)


_PLAYBOOK_SEATS: Final[Seats] = (
    (VANGUARD, 4),
    (ARTILLERY, 2),
    (SCREEN, 2),
    (ANTI_AIR, 2),
    (FIELD_SUPPORT, 1),
    (DISABLER, 1),
)
_SURGE_SEATS: Final[Seats] = ((VANGUARD, 6), (SCREEN, 3), (ANTI_AIR, 2), (DETECTOR, 1))
_SURGE_FACTORIES: Final[int] = 2


def playbooks(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """`[AIScriptsList]` playbook waves and multi-factory surges."""
    casts = country.front_casts
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        units = ctx.fielded(country, tier)
        variants = tuple(
            variants_of(_PLAYBOOK_SEATS, units, tier, required=(VANGUARD,))
        )
        if not variants:
            continue
        pool = ctx.script_list(tactics.OPENING_PLAYBOOKS)
        script = tactics.playbook_assault(pool, casts)
        for variant in variants:
            squad = Squad(
                variant.number(Series.PLAYBOOK),
                variant.label("Playbook Line"),
                variant.crew,
                script,
                Doctrine.ASSAULT,
            )
            yield from on_call(squad, gate, variant.weight(45))
    war_factory = country.factories.get(Factory.WAR_FACTORY)
    surge_crew = fill_seats(
        _SURGE_SEATS, ctx.fielded(country, 1), 1, required=(VANGUARD,)
    )
    if war_factory is not None and surge_crew is not None:
        surge = Squad(
            Series.SURGE.at(),
            "Armored Surge",
            surge_crew,
            tactics.direct_assault(casts),
            Doctrine.ASSAULT,
        )
        yield from on_call(surge, Gate.house_owns(war_factory, _SURGE_FACTORIES), 55)


_SIEGE_SEATS: Final[Seats] = ((SIEGE, 3), (VANGUARD, 2), (SCREEN, 2), (ANTI_AIR, 1))
_SIEGE_WEIGHT: Final[int] = 70
_SIEGE_COMBOS: Final[tuple[Combo, ...]] = (
    Combo(
        Series.SIEGE_AIR, "Siege + Air", Series.SIEGE, Series.AIR_STRIKE, (0, 40, 40)
    ),
    Combo(
        Series.SIEGE_ESCORT, "Escorted Siege", Series.SIEGE, Series.HUNT, (0, 35, 35)
    ),
)


def sieges(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Stand-off siege batteries escorted by armour and anti-air."""
    script = tactics.siege_assault(country.front_casts)
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        units = ctx.fielded(country, tier)
        variants = tuple(variants_of(_SIEGE_SEATS, units, tier, required=(SIEGE,)))
        if not variants:
            continue
        for variant in variants:
            squad = Squad(
                variant.number(Series.SIEGE),
                variant.label("Siege"),
                variant.crew,
                script,
                Doctrine.ASSAULT,
            )
            yield from on_call(squad, gate, variant.weight(_SIEGE_WEIGHT))
        for combo in _SIEGE_COMBOS:
            yield from combo.calls(tier, gate)


_URBAN_SEATS: Final[Seats] = (
    (VANGUARD, 2),
    (URBAN_CLEARER, 3),
    (SCREEN, 2),
    (ANTI_AIR, 1),
)


def urban_sweeps(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Combined-arms sweeps clearing occupied structures first."""
    script = tactics.urban_sweep(country.front_casts)
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        units = ctx.fielded(country, tier)
        variants = tuple(
            variants_of(_URBAN_SEATS, units, tier, required=(VANGUARD, URBAN_CLEARER))
        )
        for variant in variants:
            squad = Squad(
                variant.number(Series.URBAN),
                variant.label("Urban Sweep"),
                variant.crew,
                script,
                Doctrine.ASSAULT,
            )
            yield from on_call(squad, gate, variant.weight(30))


_BREAKER_SEATS: Final[Seats] = (
    (SIEGE, 3),
    (VANGUARD, 3),
    (EMP_BREAKER, 2),
    (ANTI_AIR, 1),
)
_TURTLE_DEFENSES_MIN: Final[int] = 3


def fortress_breakers(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Ammo-synced fortress breakers and soft-target bypasses."""
    if not ctx.defense_buildings:
        return
    units = ctx.fielded(country, TOP_TIER)
    breaker_crew = fill_seats(
        _BREAKER_SEATS, units, TOP_TIER, required=(SIEGE, VANGUARD)
    )
    if breaker_crew is not None:
        breaker = Squad(
            Series.BREAKER.at(),
            "Fortress Breaker",
            breaker_crew,
            tactics.fortress_breaker(country.front_casts),
            Doctrine.ASSAULT,
        )
        gates = (
            (f"Break {building}", Gate.enemy_owns(building, _TURTLE_DEFENSES_MIN))
            for building in ctx.defense_buildings
        )
        yield from answering(breaker, gates, 45)
    bypass_crew = fill_seats(RAID_PARTY, units, TOP_TIER, required=(STRIKER,))
    if bypass_crew is not None:
        bypass = Squad(
            Series.BYPASS.at(),
            "Turtle Bypass",
            bypass_crew,
            tactics.turtle_bypass(),
            Doctrine.SURGICAL,
        )
        gates = (
            (f"Bypass {building}", Gate.enemy_owns(building, _TURTLE_DEFENSES_MIN))
            for building in ctx.defense_buildings
        )
        yield from answering(bypass, gates, 40)


_CHRONO_QUARRIES: Final[Mapping[Quarry, str]] = frozendict(
    {
        Quarry.FACTORIES: "Factories",
        Quarry.POWER: "Power",
        Quarry.DEFENSES: "Defenses",
    }
)
_BOOST_MEMBERS_MIN: Final[int] = 4
_SUPERWEAPON_SUFFIX: Final[str] = "special"


def superweapon_assaults(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Chronosphere jumps, Iron Curtain packs and buff assaults."""
    vehicles = tuple(
        u for u in ctx.fielded(country, TOP_TIER) if u.kind is Kind.VEHICLE
    )
    yield from _chrono_assaults(country, vehicles)
    yield from _iron_curtain_assault(country, vehicles)
    yield from _boost_assaults(ctx, country)


def _chrono_assaults(country: Country, vehicles: tuple[Unit, ...]) -> Iterator[Order]:
    seats: Seats = ((VANGUARD, 4), (ARTILLERY, 2), (ANTI_AIR, 1))
    crew = fill_seats(seats, vehicles, TOP_TIER, required=(VANGUARD,))
    if not country.chronosphere or crew is None:
        return
    gate = Gate(Condition.CHRONOSPHERE_CHARGED)
    for index, (quarry, name) in enumerate(_CHRONO_QUARRIES.items(), start=1):
        squad = Squad(
            Series.CHRONO.at(index),
            f"Chrono Assault vs {name}",
            crew,
            tactics.chrono_assault(quarry, name, country.front_casts),
            Doctrine.ASSAULT,
            teams_max=1,
        )
        yield from on_call(squad, gate, 80)


def _iron_curtain_assault(
    country: Country,
    vehicles: tuple[Unit, ...],
) -> Iterator[Order]:
    # Pure MBT pack: every curtained tank shoots ground defences
    # (no `ANTI_AIR_ONLY` escort wasted on Phobos ground lines).
    curtain = country.curtain
    crew = fill_seats(((VANGUARD, 6),), vehicles, TOP_TIER, required=(VANGUARD,))
    if curtain is None or crew is None:
        return
    script = tactics.iron_curtain_assault(curtain, country.front_casts)
    squad = Squad(
        Series.CURTAIN.at(), script.name, crew, script, Doctrine.ASSAULT, teams_max=1
    )
    yield from on_call(squad, Gate(Condition.IRON_CURTAIN_CHARGED), 150)


def _boost_assaults(ctx: PlanContext, country: Country) -> Iterator[Order]:
    seats: Seats = (
        (VANGUARD, 4),
        (SCREEN, 3),
        (ARTILLERY, 2),
        (ANTI_AIR, 1),
        (INFANTRY_HERO, 1),
    )
    seen: set[int] = set()
    for cast in country.casts:
        affects = cast.affects
        if cast.home or cast.curtain or affects is None or cast.group in seen:
            continue
        seen.add(cast.group)
        reached = (u for u in ctx.fielded(country, cast.tier) if u.armor in affects)
        crew = fill_seats(seats, reached, cast.tier)
        if crew is None or sum(m.count for m in crew) < _BOOST_MEMBERS_MIN:
            continue
        label = f"{_strip_special(cast.name)} Assault"
        squad = Squad(
            Series.BOOST.at(cast.group),
            label,
            crew,
            tactics.boost_assault(cast.group, label, country.front_casts),
            Doctrine.ASSAULT,
        )
        yield from on_call(squad, Gate.house_owns(cast.building), 70)


def _strip_special(name: str) -> str:
    if name.lower().endswith(_SUPERWEAPON_SUFFIX):
        return name[: -len(_SUPERWEAPON_SUFFIX)]
    return name
