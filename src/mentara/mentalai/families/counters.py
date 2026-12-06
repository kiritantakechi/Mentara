"""Reactive counters, strategic snipes, opportunities and MCV backup."""

from typing import Final
lazy from collections.abc import Iterator

from mentara.mentalai import tactics
from mentara.mentalai.catalog import Country, Role
from mentara.mentalai.families._base import (
    RAID_PARTY,
    TOP_TIER,
    NotableUnit,
    Order,
    PlanContext,
    Series,
    answering,
    on_call,
    squadron,
)
from mentara.mentalai.model import Call, Condition, Doctrine, Gate, Member, Squad
from mentara.mentalai.slots import (
    AIR_BOMBER,
    PSIONIC_HUNTER,
    SCREEN,
    SIEGE,
    STRIKER,
    VANGUARD,
    Seats,
    counter_slot,
    fill_seats,
)

__all__ = [
    "armor_counters",
    "mcv_redeployments",
    "opportunities",
    "psionic_counters",
    "superweapon_counters",
    "tech_counters",
]

_HIGH_VALUE_COST: Final[int] = 2000
_COUNTER_THRESHOLD: Final[int] = 2
_COUNTER_STEP: Final[int] = 10
_BROKE_CREDITS: Final[int] = 500
_LEAN_CREDITS: Final[int] = 2000
_MCV_RANK: Final[int] = 1


def armor_counters(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Per-armour `[AITargetTypes]` hunters vs notable enemies."""
    made: set[int] = set()
    for index, notable in enumerate(ctx.notable):
        place = _COUNTER_STEP * ctx.counter_keys.index(notable.key) + notable.tier
        number = Series.COUNTER.at(place)
        if number not in made:
            squad = _armor_counter_squad(ctx, country, notable, number)
            if squad is None:
                continue
            made.add(number)
            yield squad
        unit = notable.unit
        single = unit.has(Role.HERO) or unit.cost >= _HIGH_VALUE_COST
        yield Call(
            Series.COUNTER_CALL.at(index),
            f"Counter {unit.id}",
            squad=number,
            gate=Gate.enemy_owns(unit.id, 1 if single else _COUNTER_THRESHOLD),
            weight=20,
        )


def _armor_counter_squad(
    ctx: PlanContext, country: Country, notable: NotableUnit, number: int
) -> Squad | None:
    key, tier = notable.key, notable.tier
    slot = counter_slot(key.armor, airborne=key.airborne, naval=key.naval)
    seats: Seats = ((slot, 5),)
    if key.airborne:
        seats = ((slot, 4), (SCREEN, 1))
    elif key.naval:
        seats = ((slot, 4),)
    crew = fill_seats(seats, ctx.fielded(country, tier), tier, required=(slot,))
    if crew is None:
        return None
    if key.airborne:
        script = tactics.sky_guard()
    else:
        hunted = tuple(n.unit.id for n in ctx.notable if n.key == key)
        script = tactics.counter_hunt(key.armor, ctx.target_list(hunted))
    label = f"Counter {key.armor}{' air' if key.airborne else ''} T{tier}"
    return Squad(number, label, crew, script, Doctrine.COUNTER)


def psionic_counters(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Psionic-immune hunters eliminating enemy mind controllers."""
    if not ctx.mind_controllers:
        return
    crew = fill_seats(
        ((PSIONIC_HUNTER, 5),),
        ctx.fielded(country, TOP_TIER),
        TOP_TIER,
        required=(PSIONIC_HUNTER,),
    )
    if crew is None:
        return
    squad = Squad(
        Series.PSIONIC_HUNT.at(),
        "Psionic Hunters",
        crew,
        tactics.psionic_hunt(),
        Doctrine.COUNTER,
    )
    gates = (
        (f"Psionic Hunt vs {target}", Gate.enemy_owns(target))
        for target in ctx.mind_controllers
    )
    yield from answering(squad, gates, 35)


def superweapon_counters(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Ground snipes and urgent air snipes vs superweapons."""
    units = ctx.fielded(country, TOP_TIER)
    # Omit `ANTI_AIR_ONLY` so every member shoots the superweapon.
    ground_crew = fill_seats(
        ((VANGUARD, 4), (SIEGE, 2)), units, TOP_TIER, required=(VANGUARD,)
    )
    if ground_crew is not None:
        squad = Squad(
            Series.SNIPE.at(),
            "Superweapon Snipe",
            ground_crew,
            tactics.superweapon_snipe(country.front_casts),
            Doctrine.COUNTER,
        )
        gates = (
            (f"Snipe {building}", Gate.enemy_owns(building))
            for building in ctx.superweapon_buildings
        )
        yield from answering(squad, gates, 60)
    bombers = fill_seats(((AIR_BOMBER, 1),), units, TOP_TIER)
    if bombers is None:
        return
    air_crew = squadron(bombers[0].unit)
    for place, building in enumerate(ctx.superweapon_buildings, start=1):
        index = ctx.catalog.building_index(building)
        script = tactics.air_snipe(building, index)
        squad = Squad(
            Series.AIR_SNIPE.at(place),
            script.name,
            air_crew,
            script,
            Doctrine.SCRAMBLE,
            max_teams=1,
        )
        yield from on_call(squad, Gate.enemy_owns(building), 60)


def tech_counters(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Decapitate enemy `PowersUpBuilding` upgrades via Phobos."""
    if not ctx.tech_upgrades:
        return
    crew = fill_seats(
        RAID_PARTY,
        ctx.fielded(country, TOP_TIER),
        TOP_TIER,
        required=(STRIKER,),
    )
    if crew is None:
        return
    squad = Squad(
        Series.TECH_SNIPE.at(),
        "Tech Decapitation",
        crew,
        tactics.tech_decapitation(),
        Doctrine.SURGICAL,
    )
    gates = (
        (f"Decapitate {upgrade}", Gate.enemy_owns(upgrade))
        for upgrade in ctx.tech_upgrades
    )
    yield from answering(squad, gates, 50)


def opportunities(_ctx: PlanContext, _country: Country) -> Iterator[Order]:
    """Exploit enemy low power, blackouts and credit shortages."""
    strained = Gate(Condition.ENEMY_POWER_LOW)
    blackout = Gate(Condition.ENEMY_POWER_SHORT)
    lean = Gate.enemy_credits_under(_LEAN_CREDITS)
    broke = Gate.enemy_credits_under(_BROKE_CREDITS)
    for tier in (1, 2):
        beside = Series.BLITZ if tier > 1 else Series.FEINT
        yield Call(
            Series.GRID.at(tier),
            f"Grid Strike T{tier}",
            squad=Series.POWER_RAID.variant(tier),
            gate=strained,
            weight=80,
        )
        yield Call(
            Series.STARVE.at(tier),
            f"Starve T{tier}",
            squad=Series.ECONOMY_RAID.variant(tier),
            gate=lean,
            weight=60,
        )
        yield Call(
            Series.BLACKOUT.at(tier),
            f"Blackout Assault T{tier}",
            squad=Series.LINE.variant(tier),
            gate=blackout,
            weight=150,
            support=beside.variant(tier),
        )
        yield Call(
            Series.FINISH.at(tier),
            f"Finishing Hunt T{tier}",
            squad=Series.HUNT.variant(tier),
            gate=broke,
            weight=100,
            support=Series.ECONOMY_RAID.variant(tier),
        )


def mcv_redeployments(ctx: PlanContext, country: Country) -> Iterator[Order]:
    """Rebuild and deploy a replacement MCV when the yard is lost."""
    if country.mcv is None or country.construction_yard is None:
        return
    mcv = ctx.catalog.units[country.mcv.lower()]
    script = tactics.mcv_redeployment()
    squad = Squad(
        Series.YARD.at(),
        script.name,
        (Member(1, mcv, _MCV_RANK),),
        script,
        Doctrine.HOLD,
        max_teams=1,
    )
    yield from on_call(squad, Gate.house_lacks(country.construction_yard), 500)
