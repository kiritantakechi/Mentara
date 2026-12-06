"""Fast ground raids, SEAD strikes and economic disruption."""

from dataclasses import dataclass
from typing import Final, final
lazy from collections.abc import Callable, Iterator

from mentara.mentalai import tactics
from mentara.mentalai.families._base import (
    RAID_PARTY,
    TOP_TIER,
    UPPER_TIERS,
    Order,
    PlanContext,
    Series,
    answering,
    at_tier,
    on_call,
    variants_of,
)
from mentara.mentalai.model import Conduct, Doctrine, Gate, Squad
from mentara.mentalai.slots import (
    RAIDER,
    SKIRMISHER,
    STEALTH_RAIDER,
    STRIKER,
    Seats,
    fill_seats,
)
lazy from mentara.mentalai.catalog import Country
lazy from mentara.mentalai.tactics import Script

__all__ = ["adaptive_raids", "anti_boom_raids", "raids", "sead_strikes"]


@final
@dataclass(frozen=True, slots=True)
class _RaidSpec:
    """Specification of a standing single-role raid family."""

    series: Series
    name: str
    build_script: Callable[[], Script]
    seats: Seats
    tiers: tuple[int, ...]
    weight: int
    doctrine: Conduct


_RAIDS: Final[tuple[_RaidSpec, ...]] = (
    _RaidSpec(
        Series.BLITZ,
        "Blitz",
        tactics.blitz_raid,
        RAID_PARTY,
        (2, 3),
        40,
        Doctrine.RAID,
    ),
    _RaidSpec(
        Series.FEINT,
        "Feint",
        tactics.feint_raid,
        ((SKIRMISHER, 4),),
        (1, 2),
        30,
        Doctrine.FEINT,
    ),
    _RaidSpec(
        Series.ECONOMY_RAID,
        "Economy Raid",
        tactics.economy_raid,
        ((RAIDER, 4),),
        (1, 2),
        40,
        Doctrine.RAID,
    ),
    _RaidSpec(
        Series.POWER_RAID,
        "Power Raid",
        tactics.power_raid,
        ((STRIKER, 3), (SKIRMISHER, 2)),
        (1, 2, 3),
        30,
        Doctrine.RAID,
    ),
    _RaidSpec(
        Series.STEALTH_RAID,
        "Stealth Raid",
        tactics.stealth_raid,
        ((STEALTH_RAIDER, 4),),
        (1, 2, 3),
        30,
        Doctrine.RAID,
    ),
)

_GREEDY_HARVESTERS_MIN: Final[int] = 4


def raids(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Standing blitzes, feints, economy, power, stealth raids."""
    for spec in _RAIDS:
        script = spec.build_script()
        for tier in spec.tiers:
            gate = at_tier(country, tier)
            if gate is None:
                continue
            for variant in variants_of(spec.seats, ctx.fielded(country, tier), tier):
                squad = Squad(
                    variant.number(spec.series),
                    variant.label(spec.name),
                    variant.crew,
                    script,
                    spec.doctrine,
                )
                yield from on_call(squad, gate, variant.weight(spec.weight))


def adaptive_raids(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """`[AIScriptsList]` multi-playbook surgical raids at T2 and T3."""
    for tier in UPPER_TIERS:
        gate = at_tier(country, tier)
        if gate is None:
            continue
        units = ctx.fielded(country, tier)
        variants = tuple(variants_of(RAID_PARTY, units, tier, required=(STRIKER,)))
        if not variants:
            continue
        pool = ctx.script_list(tactics.RAID_PLAYBOOKS)
        script = tactics.adaptive_raid(pool)
        for variant in variants:
            squad = Squad(
                variant.number(Series.ADAPTIVE_RAID),
                variant.label("Adaptive Raid"),
                variant.crew,
                script,
                Doctrine.SURGICAL,
            )
            yield from on_call(squad, gate, variant.weight(30))


def sead_strikes(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """SEAD strikes against enemy inhibitors and gap generators."""
    crew = fill_seats(
        RAID_PARTY,
        ctx.fielded(country, TOP_TIER),
        TOP_TIER,
        required=(STRIKER,),
    )
    if crew is None:
        return
    if ctx.inhibitor_buildings:
        inhibitor = Squad(
            Series.INHIBITOR_SEAD.at(),
            "SEAD Inhibitor Strike",
            crew,
            tactics.sead_inhibitor(),
            Doctrine.SURGICAL,
        )
        gates = (
            (f"SEAD vs {building}", Gate.enemy_owns(building))
            for building in ctx.inhibitor_buildings
        )
        yield from answering(inhibitor, gates, 45)
    if ctx.gap_buildings:
        generator = Squad(
            Series.GENERATOR_SEAD.at(),
            "SEAD Generator Strike",
            crew,
            tactics.sead_generator(),
            Doctrine.SURGICAL,
        )
        gates = (
            (f"Generator Strike vs {building}", Gate.enemy_owns(building))
            for building in ctx.gap_buildings
        )
        yield from answering(generator, gates, 35)


def anti_boom_raids(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Reactive raids punishing greedy multi-harvester or tech booms."""
    if not ctx.harvesters and not ctx.economy_buildings:
        return
    crew = fill_seats(
        ((STRIKER, 3), (RAIDER, 2)),
        ctx.fielded(country, 2),
        2,
        required=(STRIKER,),
    )
    if crew is None:
        return
    squad = Squad(
        Series.ANTI_BOOM.at(),
        "Anti-Boom Raid",
        crew,
        tactics.anti_boom_raid(),
        Doctrine.SURGICAL,
    )
    harvester_gates = (
        (f"Punish {harv}", Gate.enemy_owns(harv, _GREEDY_HARVESTERS_MIN))
        for harv in ctx.harvesters
    )
    economy_gates = (
        (f"Punish {building}", Gate.enemy_owns(building))
        for building in ctx.economy_buildings
    )
    yield from answering(squad, (*harvester_gates, *economy_gates), 45)
