"""What every family is written in.

The `Series` table (the block of four-digit numbers each kind of squad
owns), the cross-country `PlanContext`, the gates that hold a trigger
to its tier, and the helpers that turn a crew into `Squad` and `Call`
orders.
"""

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from enum import Enum, unique
from typing import Final, final

from mentara.mentalai.catalog import (
    TIERS,
    TOP_TIER,
    UPPER_TIERS,
    Catalog,
    Country,
    Factory,
    Role,
    Unit,
)
from mentara.mentalai.model import Call, Crew, Gate, Member, Order, Squad
from mentara.mentalai.slots import SKIRMISHER, STRIKER, Seats, Slot, fill_seats
lazy from mentara.mentalai.tactics import Script

__all__ = [
    "COMBAT_ROLES",
    "OFF_GROUND_ROLES",
    "RAID_PARTY",
    "RESERVED_ROLES",
    "TIERS",
    "TOP_TIER",
    "UPPER_TIERS",
    "ByTier",
    "Combo",
    "CounterKey",
    "Family",
    "NotableUnit",
    "PlanContext",
    "Series",
    "Variant",
    "alone",
    "answering",
    "at_tier",
    "from_tier",
    "joined",
    "on_call",
    "roster",
    "squadron",
    "unlocked_by",
    "variants_of",
    "when_owned",
]

type Family = Callable[[PlanContext, Country], Iterator[Order]]
type ByTier = tuple[int, int, int]


# A tier's variants are numbered ten apart, by rank.
_VARIANT_STEP: Final[int] = 10


@unique
class Series(Enum):
    """The block of four-digit numbers one kind of squad owns.

    A squad's or a trigger's number is its series' first number plus a
    place: a tier, a variant, or a count of units or buildings. Each
    kind of squad has a block to itself, so no two families share
    numbers and a place that runs past its block is an error here, not
    a collision between two modules' offsets. `overlays/README.md`
    lists the blocks.
    """

    LINE = range(100, 150)
    GRAND_LINE = range(150, 200)
    FLANK = range(200, 300)
    HUNT = range(300, 400)
    LINE_AIR = range(400, 500)
    SIEGE = range(500, 600)
    SIEGE_AIR = range(600, 700)
    BLITZ = range(700, 800)
    FEINT = range(800, 900)
    ECONOMY_RAID = range(900, 1000)
    POWER_RAID = range(1000, 1100)
    STEALTH_RAID = range(1100, 1200)
    PINCER = range(1200, 1300)
    AIR_STRIKE = range(1300, 1400)
    FEINT_STRIKE = range(1400, 1500)
    WATCH = range(1500, 1510)
    POST = range(1510, 1600)
    PATROL = range(1600, 1700)
    TECH_GUARD = range(1700, 1800)
    SKY_GUARD = range(1800, 1900)
    SNIPE = range(1900, 1950)
    AIR_SNIPE = range(1950, 2000)
    CAPTURE = range(2000, 2100)
    GARRISON = range(2100, 2200)
    BATTLE_BUNKER = range(2200, 2300)
    TANK_BUNKER = range(2300, 2400)
    BIO_REACTOR = range(2400, 2500)
    HIJACK = range(2500, 2600)
    SPY = range(2600, 2700)
    DROP = range(2700, 2800)
    BRIDGE = range(2800, 2900)
    STARVE = range(2900, 3000)
    NAVY = range(3000, 3100)
    SUB_HUNT = range(3100, 3200)
    BOMBARDMENT = range(3200, 3300)
    FLOTILLA = range(3300, 3400)
    SIEGE_ESCORT = range(3400, 3500)
    CHRONO = range(3500, 3600)
    CURTAIN = range(3600, 3700)
    BOOST = range(3700, 3800)
    BLACKOUT = range(3800, 3900)
    FINISH = range(3900, 4000)
    GRID = range(4000, 4100)
    SQUADRON = range(4100, 4200)
    HERO = range(4200, 4300)
    DEPLOYER = range(4300, 4350)
    EMPLACEMENT = range(4350, 4400)
    SABOTEUR = range(4400, 4500)
    CARRIER = range(4500, 4600)
    STRIKE_GROUP = range(4600, 4700)
    CHARGE = range(4700, 4800)
    CURTAIN_CHARGE = range(4800, 4900)
    HERO_DROP = range(4900, 4925)
    HERO_SEA_DROP = range(4925, 4950)
    HERO_AIR_DROP = range(4950, 5000)
    # One trigger per notable enemy unit, and one squad per armour and
    # tier: both need more than a hundred numbers.
    COUNTER_CALL = range(5000, 6000)
    COUNTER = range(6000, 8000)
    AIR_SUPPORT = range(8000, 8100)
    MINER_HUNT = range(8100, 8200)
    AIR_COVER = range(8200, 8300)
    INTERCEPT = range(8300, 8400)
    LANDING = range(8400, 8500)
    PSYCHIC = range(8500, 8550)
    PSYCHIC_POST = range(8550, 8600)
    COMPANY = range(8600, 8700)
    SPECIALIST = range(8700, 8800)
    ESCORT = range(8800, 8900)
    MINER_GUARD = range(8900, 9000)
    PLAYBOOK = range(9000, 9051)
    SURGE = range(9051, 9060)
    ADAPTIVE_RAID = range(9060, 9100)
    URBAN = range(9100, 9150)
    SENTRY = range(9150, 9200)
    PSIONIC_HUNT = range(9200, 9300)
    INHIBITOR_SEAD = range(9300, 9350)
    GENERATOR_SEAD = range(9350, 9400)
    BREAKER = range(9400, 9450)
    BYPASS = range(9450, 9500)
    ANTI_BOOM = range(9500, 9600)
    AMPHIBIOUS = range(9600, 9650)
    RIVER_PINCER = range(9650, 9700)
    TUNNEL_DROP = range(9700, 9740)
    TUNNEL_AMBUSH = range(9740, 9760)
    TEMPORAL = range(9760, 9800)
    TECH_SNIPE = range(9800, 9850)
    RAPID_RESPONSE = range(9850, 9900)
    YARD = range(9900, 10000)

    @classmethod
    def holding(cls, number: int) -> Series:
        """The series whose block holds a number.

        Args:
            number: A squad's or a trigger's number.

        Returns:
            The series.

        Raises:
            ValueError: If no series holds the number.
        """
        for series in cls:
            if number in series.value:
                return series
        msg = f"no series holds the number {number}"
        raise ValueError(msg)

    def at(self, place: int = 0) -> int:
        """The number at a place in the block.

        Args:
            place: A tier, a variant or a count, from 0.

        Returns:
            The number.

        Raises:
            ValueError: If the place lies outside the block.
        """
        block = self.value
        if not 0 <= place < len(block):
            msg = f"Series.{self.name} has no place {place}: it holds {len(block)}"
            raise ValueError(msg)
        return block[place]

    def variant(self, tier: int, rank: int = 0) -> int:
        """The number of a tier's `rank`-th best filling."""
        return self.at(_VARIANT_STEP * rank + tier)


@final
@dataclass(frozen=True, slots=True)
class CounterKey:
    """Armour and domain bucket for enemy units countered alike."""

    armor: str
    airborne: bool
    naval: bool


@final
@dataclass(frozen=True, slots=True)
class NotableUnit:
    """An enemy unit worth a counter, with its earliest tier."""

    unit: Unit
    tier: int
    key: CounterKey


# Mutable pools (`target_lists`, `script_lists`) grow in index order.
@final
@dataclass(slots=True)
class PlanContext:
    """Cross-country rules summaries shared by tactical families."""

    catalog: Catalog
    notable: tuple[NotableUnit, ...]
    counter_keys: tuple[CounterKey, ...]
    airfields: tuple[str, ...]
    air_unlockers: tuple[str, ...]
    shipyards: tuple[str, ...]
    superweapon_buildings: tuple[str, ...]
    defense_buildings: tuple[str, ...]
    inhibitor_buildings: tuple[str, ...]
    gap_buildings: tuple[str, ...]
    mind_controllers: tuple[str, ...]
    tech_upgrades: tuple[str, ...]
    economy_buildings: tuple[str, ...]
    harvesters: tuple[str, ...]
    target_lists: list[tuple[str, ...]] = field(default_factory=list)
    script_lists: list[tuple[Script, ...]] = field(default_factory=list)

    @classmethod
    def build(cls, catalog: Catalog) -> PlanContext:
        """Precompute cross-country target sets from `catalog`."""
        countries = catalog.countries
        notable = _notable_units(catalog)
        keys = {item.key for item in notable}
        mc_units = (
            catalog.units[name].id
            for c in countries
            for name in c.units
            if name in catalog.units
            and catalog.units[name].has(Role.MIND_CONTROL)
            and not catalog.units[name].has(Role.PLAYER_VERSION)
        )
        return cls(
            catalog=catalog,
            notable=notable,
            counter_keys=tuple(
                sorted(keys, key=lambda k: (k.airborne, k.naval, k.armor))
            ),
            airfields=_unique(b for c in countries for b in c.airfields),
            air_unlockers=_unique(b for c in countries for b in c.air_unlockers),
            shipyards=_unique(
                c.factories[Factory.SHIPYARD]
                for c in countries
                if Factory.SHIPYARD in c.factories
            ),
            superweapon_buildings=_unique(
                b for c in countries for b in c.superweapon_buildings
            ),
            defense_buildings=_unique(
                b for c in countries for b in c.defense_buildings
            ),
            inhibitor_buildings=_unique(
                b for c in countries for b in c.inhibitor_buildings
            ),
            gap_buildings=_unique(b for c in countries for b in c.gap_buildings),
            mind_controllers=_unique(
                (*(b for c in countries for b in c.mind_control_buildings), *mc_units)
            ),
            tech_upgrades=_unique(b for c in countries for b in c.tech_upgrades),
            economy_buildings=_unique(
                b for c in countries for b in c.economy_buildings
            ),
            harvesters=_unique(h for c in countries for h in c.harvesters),
        )

    def target_list(self, units: tuple[str, ...]) -> int:
        """Return the 0-based `[AITargetTypes]` index for `units`."""
        if units not in self.target_lists:
            self.target_lists.append(units)
        return self.target_lists.index(units)

    def script_list(self, scripts: tuple[Script, ...]) -> int:
        """Return the 0-based `[AIScriptsList]` index for `scripts`."""
        if scripts not in self.script_lists:
            self.script_lists.append(scripts)
        return self.script_lists.index(scripts)

    def fielded(self, country: Country, tier: int) -> tuple[Unit, ...]:
        """Units `country` can field up to `tier`."""
        return self.catalog.fielded(country, tier)


def _unique(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(names))


_NOTABLE_COST: Final[int] = 1000
_NON_NOTABLE_ROLES: Final[frozenset[Role]] = frozenset(
    {Role.HARVESTER, Role.MCV, Role.DEPLOYER, Role.ENGINEER, Role.INFILTRATOR}
)


def _is_notable(unit: Unit) -> bool:
    if unit.roles & _NON_NOTABLE_ROLES or not unit.roles & {
        Role.ARMED,
        Role.ANTI_AIR,
    }:
        return False
    return (
        unit.cost >= _NOTABLE_COST
        or unit.has(Role.HERO)
        or unit.has(Role.AIRBORNE, Role.ARMED)
        or unit.has(Role.NAVAL, Role.ARTILLERY)
    )


def _notable_units(catalog: Catalog) -> tuple[NotableUnit, ...]:
    tiers: dict[str, int] = {}
    for country in catalog.countries:
        for name, tier in country.units.items():
            unit = catalog.units.get(name)
            if unit is not None and _is_notable(unit):
                tiers[unit.id] = min(tiers.get(unit.id, tier), tier)
    return tuple(
        NotableUnit(
            unit=unit,
            tier=tiers[unit.id],
            key=CounterKey(
                armor=unit.armor,
                airborne=unit.has(Role.AIRBORNE),
                naval=unit.has(Role.NAVAL),
            ),
        )
        for unit in catalog.units.values()
        if unit.id in tiers
    )


# --- Tier-safe trigger gates -----------------------------------------


def at_tier(country: Country, tier: int) -> Gate | None:
    """Active while `country` stands at `tier`."""
    building = country.gates.get(max(tier, 2))
    if building is None:
        return None
    return Gate.house_lacks(building) if tier == 1 else Gate.house_owns(building)


def from_tier(
    country: Country, tier: int, *, factory: Factory = Factory.BARRACKS
) -> Gate | None:
    """Active from `tier` onward once its unlocking building stands."""
    building = country.factories.get(factory) if tier == 1 else country.gates.get(tier)
    return None if building is None else Gate.house_owns(building)


def unlocked_by(country: Country, crew: Crew, *, floor: int = 1) -> Gate | None:
    """Active once the highest-tier member of `crew` is unlocked."""
    tiers = (country.units[member.unit.id.lower()] for member in crew)
    return from_tier(country, max(floor, *tiers))


def when_owned(building: str | None) -> Gate | None:
    """Active once the house owns `building`, if buildable."""
    return None if building is None else Gate.house_owns(building)


# --- Squad & call constructors ---------------------------------------

_SOLO_RANK: Final[int] = 8
_FLIGHT_SIZE: Final[int] = 4
_DOCKED_FLIGHT_SIZE: Final[int] = 2
_VARIANT_SHARES: Final[tuple[float, ...]] = (1.0, 0.6, 0.4)


def alone(unit: Unit, count: int) -> Crew:
    """Build a single-type crew of `count` units."""
    return (Member(count, unit, _SOLO_RANK),)


def joined(*crews: Crew) -> Crew:
    """Several crews as one.

    A unit two of them seat is one member: its counts add up and it
    keeps the higher rank. Members stay in the order they first appear.
    """
    merged: dict[str, Member] = {}
    for member in (member for crew in crews for member in crew):
        seated = merged.get(member.unit.id)
        merged[member.unit.id] = (
            member
            if seated is None
            else Member(
                seated.count + member.count,
                member.unit,
                max(seated.rank, member.rank),
            )
        )
    return tuple(merged.values())


def squadron(craft: Unit) -> Crew:
    """Build a standard aircraft flight respecting pad limits."""
    size = _DOCKED_FLIGHT_SIZE if craft.has(Role.DOCKED) else _FLIGHT_SIZE
    return alone(craft, size)


def on_call(squad: Squad, gate: Gate, weight: int) -> Iterator[Order]:
    """Yield `squad` together with a matching `Call`."""
    yield squad
    yield Call(squad.number, squad.label, squad=squad.number, gate=gate, weight=weight)


def answering(
    squad: Squad, gates: Iterable[tuple[str, Gate]], weight: int, *, step: int = 1
) -> Iterator[Order]:
    """Yield `squad` and one reactive `Call` per `(label, gate)`.

    The calls are numbered on from the squad, `step` apart, and stay in
    its series' block.

    Raises:
        ValueError: If there are more gates than the block has numbers
            for.
    """
    yield squad
    block = Series.holding(squad.number).value
    for index, (label, gate) in enumerate(gates, start=1):
        number = squad.number + step * index
        if number not in block:
            msg = f"{squad.label}: call {index} ({label}) runs past its series"
            raise ValueError(msg)
        yield Call(number, label, squad=squad.number, gate=gate, weight=weight)


@final
@dataclass(frozen=True, slots=True)
class Variant:
    """One distinct slot filling (`rank=0` best, then fallbacks)."""

    tier: int
    rank: int
    crew: Crew

    def number(self, series: Series) -> int:
        return series.variant(self.tier, self.rank)

    def label(self, name: str) -> str:
        letter = f" {chr(ord('A') + self.rank)}" if self.rank else ""
        return f"{name} T{self.tier}{letter}"

    def weight(self, base_weight: int) -> int:
        return max(1, round(base_weight * _VARIANT_SHARES[self.rank]))


def variants_of(
    seats: Seats,
    units: tuple[Unit, ...],
    tier: int,
    *,
    required: tuple[Slot, ...] = (),
) -> Iterator[Variant]:
    """Yield distinct fillings of `seats` across variant ranks."""
    seen: set[tuple[tuple[int, str], ...]] = set()
    for rank in range(len(_VARIANT_SHARES)):
        crew = fill_seats(seats, units, tier, required=required, rank=rank)
        if crew is None:
            continue
        signature = tuple((member.count, member.unit.id) for member in crew)
        if signature not in seen:
            seen.add(signature)
            yield Variant(tier, rank, crew)


@final
@dataclass(frozen=True, slots=True)
class Combo:
    """Synchronized two-team trigger launching `lead` + `support`."""

    series: Series
    name: str
    lead: Series
    support: Series
    weights: ByTier

    def calls(self, tier: int, gate: Gate) -> Iterator[Call]:
        weight = self.weights[tier - 1]
        if weight:
            yield Call(
                self.series.at(tier),
                f"{self.name} T{tier}",
                squad=self.lead.variant(tier),
                gate=gate,
                weight=weight,
                support=self.support.variant(tier),
            )


# Fast vehicles that hurt buildings, and skirmishers: the party every
# raid on a base's soft parts takes.
RAID_PARTY: Final[Seats] = ((STRIKER, 4), (SKIRMISHER, 2))

# --- Roster predicates -----------------------------------------------

COMBAT_ROLES: Final[frozenset[Role]] = frozenset({Role.ARMED, Role.EFFECT})
RESERVED_ROLES: Final[frozenset[Role]] = frozenset(
    {
        Role.HARVESTER,
        Role.MCV,
        Role.DEPLOYER,
        Role.ENGINEER,
        Role.INFILTRATOR,
        Role.HERO,
        Role.TRANSPORT,
        Role.CHARGER,
    }
)
OFF_GROUND_ROLES: Final[frozenset[Role]] = frozenset({Role.AIRBORNE, Role.NAVAL})


def roster(
    ctx: PlanContext, country: Country, fits: Callable[[Unit], bool]
) -> Iterator[tuple[Unit, int]]:
    """Yield `(unit, tier)` for each fielded unit matching `fits`."""
    for name, tier in country.units.items():
        unit = ctx.catalog.units.get(name)
        if unit is None or unit.has(Role.PLAYER_VERSION) or not fits(unit):
            continue
        yield unit, tier
