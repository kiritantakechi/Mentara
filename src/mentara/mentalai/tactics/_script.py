"""The words every tactic is written in.

Action numbers, target classes, timings, and the line builders that
turn them into script lines. The domain modules beside this one write
their scripts in these words and never in bare numbers.
"""

from dataclasses import dataclass, field
from enum import IntEnum, unique
from typing import Final, Protocol, final

__all__ = [
    "AGENT_RETRY",
    "AGENT_TIMEOUT",
    "AGENT_TRIES",
    "ALERT_PAUSE",
    "ALERT_SWEEPS",
    "ALL_ARRIVE",
    "ALL_MUST_ARRIVE",
    "ARRIVAL_FIGHT",
    "BOARD",
    "BONUS_WEIGHT",
    "BREAK_IN",
    "CAST_GROUPS_MAX",
    "CAST_TIMEOUT",
    "CERTAIN",
    "CLOSER_OFFSET",
    "CLOSER_TIMEOUT",
    "COUNTER_PAUSE",
    "DEPLOY",
    "DISMOUNT",
    "DROP_DISTANCE",
    "ESCORT_STOP",
    "ESCORT_STOPS",
    "ESCORT_TIMEOUT",
    "FLANK_DISTANCE",
    "FLANK_TIMEOUT",
    "HUNT",
    "HUNT_MISSION",
    "HUNT_PROOF",
    "KILL_REWARD",
    "LOAD",
    "MOP_UP",
    "NEAREST",
    "ONCE",
    "PATROL_STOP",
    "PUSH_PAUSE",
    "QRF_SWEEPS",
    "QRF_TIMEOUT",
    "RAID_PROOF",
    "REARM_TIMEOUT",
    "REGROUP",
    "RETURN_SCRIPT",
    "SAIL_TIMEOUT",
    "SENTRY_STOP",
    "SORTIE_WINDOW",
    "SPY_SKIP_PERCENT",
    "STAGE_FIGHT",
    "STAGE_TIMEOUT",
    "STAND_SECONDS",
    "STRIKE_WINDOW",
    "SUCCESS",
    "TAKE_VEHICLES",
    "UNLOAD",
    "UNLOAD_KEEP_ALL",
    "UNLOAD_KEEP_PASSENGERS",
    "WAIT_AMMO",
    "WATCH_SECONDS",
    "Action",
    "Draft",
    "Line",
    "Lines",
    "Quarry",
    "Script",
    "ScriptCode",
    "Strike",
    "Target",
    "attack",
    "cast_groups",
    "first_kill",
    "gather",
    "guard",
    "jump",
    "post_lines",
    "proven",
    "push",
    "rearm",
    "stage",
    "strike",
    "strike_farther",
    "strike_farther_threat",
    "strike_listed",
    "strike_threat",
    "timed",
    "tries",
    "wreck_building",
]

type Line = tuple[int, int]
type Lines = tuple[Line, ...]


class Quarry(IntEnum):
    """`IntEnum` for vanilla attack (`0,q`) quarry codes in INI."""

    ANYTHING = 1
    STRUCTURES = 2
    HARVESTERS = 3
    INFANTRY = 4
    VEHICLES = 5
    FACTORIES = 6
    DEFENSES = 7
    POWER = 9
    OCCUPIED = 10


class Target(IntEnum):
    """`IntEnum` for Phobos attack and move target-type codes in INI."""

    ANYTHING = 1
    STRUCTURES = 2
    ORE_MINERS = 3
    INFANTRY = 4
    VEHICLES = 5
    FACTORIES = 6
    DEFENSES = 7
    HOUSE_THREATS = 8
    POWER = 9
    OCCUPIED = 10
    TECH = 11
    REFINERY = 12
    MIND_CONTROLLER = 13
    AIR_UNITS = 14
    NAVAL = 15
    DISRUPTORS = 16
    GROUND_VEHICLES = 17
    ECONOMY = 18
    BARRACKS = 19
    VEHICLE_FACTORY = 20
    AIRCRAFT_FACTORY = 21
    RADAR = 22
    TECH_LAB = 23
    NAVAL_FACTORY = 24
    SUPERWEAPON = 25
    CONSTRUCTION_YARD = 26
    NEUTRALS = 27
    GENERATORS = 28
    RADAR_JAMMER = 29
    INHIBITORS = 30
    NAVAL_UNITS = 31
    MOBILE_UNITS = 32
    CAPTURABLE = 33
    AREA_THREATS = 34
    VEHICLE_AND_NAVAL_FACTORY = 35
    NON_DEFENSIVE_STRUCTURES = 36
    BROKEN_BRIDGE_HUT = 37


@unique
class ScriptCode(IntEnum):
    """Central collision-free registry of `MNTSC<code>` script IDs."""

    # Combined-arms assaults and opening sub-playbooks.
    DIRECT_ASSAULT = 1000
    PLAYBOOK_ASSAULT = 1050
    FLANK_ASSAULT = 1100
    HUNT_ASSAULT = 1200
    OPENING_BLACKOUT = 1501
    OPENING_INDUSTRIAL = 1502
    OPENING_URBAN = 1503
    OPENING_ATTRITION = 1504
    OPENING_REAR_HOOK = 1505
    SIEGE_ASSAULT = 2000
    SUPERWEAPON_SNIPE = 2100
    TECH_DECAPITATION = 2150
    URBAN_SWEEP = 2200
    PSIONIC_HUNT = 2300
    FORTRESS_BREAKER = 2400

    # Fast raids, SEAD and raid sub-playbooks.
    BLITZ_RAID = 3000
    FEINT_RAID = 3100
    ECONOMY_RAID = 3200
    POWER_RAID = 3300
    STEALTH_RAID = 3400
    ADAPTIVE_RAID = 3500
    RAID_SOFT_SWEEP = 3501
    RAID_BLACKOUT = 3502
    RAID_STARVE = 3503
    RAID_TECH_BLIND = 3504
    RAID_FAR_HARASS = 3505
    SEAD_INHIBITOR = 3600
    SEAD_GENERATOR = 3610
    TURTLE_BYPASS = 3700
    ANTI_BOOM_RAID = 3800
    AMPHIBIOUS_RAID = 3850
    TEMPORAL_STRIKE = 3900

    # Air power.
    AIR_STRIKE_VEHICLES = 4001
    AIR_STRIKE_INFANTRY = 4002
    AIR_STRIKE_BUILDINGS = 4003
    MINER_HUNT = 4100
    AIR_SUPPORT = 4200
    AIR_COVER = 4300
    AIR_INTERCEPT = 4400

    # Base defence, patrols and QRF.
    BASE_WATCH = 5000
    BASE_PATROL = 5100
    SKY_GUARD = 5200
    TECH_GUARD = 5300
    BUILDING_POST_BASE = 5400
    MINER_GUARD = 5500
    SENTRY_PATROL = 5600
    RAPID_RESPONSE = 5700

    # Covert operations, transport drops and landings.
    TECH_CAPTURE = 6000
    CIVILIAN_GARRISON = 6100
    BATTLE_BUNKER_GARRISON = 6200
    TANK_BUNKER_GARRISON = 6300
    BIO_REACTOR_GARRISON = 6400
    VEHICLE_HIJACK = 6500
    BRIDGE_REPAIR = 6600
    BUILDING_INFILTRATION_BASE = 7000
    TRANSPORT_DROP_BASE = 7100
    TRANSPORT_RUSH_BASE = 7400
    SEA_LANDING_BASE = 7500
    TUNNEL_RUSH_BASE = 7600

    # Superweapons, full-roster doctrines and naval fleets.
    MCV_REDEPLOYMENT = 8000
    CHRONO_ASSAULT_BASE = 8100
    IRON_CURTAIN_ASSAULT = 8200
    BOOST_ASSAULT_BASE = 8300
    YARD_DECAPITATION = 8400
    FORWARD_DEPLOYMENT = 8500
    HOME_EMPLACEMENT = 8510
    SABOTAGE_RAID_VEHICLES = 8601
    SABOTAGE_RAID_INFANTRY = 8602
    SABOTAGE_RAID_BUILDINGS = 8603
    MOUNTED_ASSAULT = 8700
    MECHANISED_ASSAULT = 8710
    SUICIDE_CHARGE_VEHICLES = 8801
    SUICIDE_CHARGE_INFANTRY = 8802
    SUICIDE_CHARGE_BUILDINGS = 8803
    PSYCHIC_ASSAULT = 8900
    CURTAIN_CHARGE_VEHICLES = 8901
    CURTAIN_CHARGE_INFANTRY = 8902
    CURTAIN_CHARGE_BUILDINGS = 8903
    PSYCHIC_POST = 8910
    NAVAL_LINE = 9000
    NAVAL_HUNT = 9100
    NAVAL_BOMBARDMENT = 9200
    COUNTER_HUNT_BASE = 9500

    # Indexed building / target-list script families.
    HERO_DROP_BASE = 72000
    AIR_SNIPE_BASE = 73000
    SUPPORT_ESCORT_BASE = 74000


class Action(IntEnum):
    """`IntEnum` for script action codes emitted into `aimo.ini`."""

    ATTACK = 0
    JUMP = 6
    UNLOAD = 8
    DEPLOY = 9
    MISSION = 11
    LOAD = 14
    ATTACK_BUILDING = 46
    MOVE_TO_BUILDING = 47
    SUCCESS = 49
    GATHER_AT_ENEMY = 53
    REGROUP_AT_BASE = 54
    TEAM_CAST = 55
    CHRONOSHIFT_TO_THREAT = 57
    ENTER_TANK_BUNKER = 61
    ENTER_BIO_REACTOR = 62
    OCCUPY_BATTLE_BUNKER = 63
    GARRISON = 64
    TAKE_VEHICLES = 67
    STRIKE = 10000
    STRIKE_FARTHER = 10005
    STRIKE_THREAT = 10010
    STRIKE_LISTED = 10012
    STRIKE_FARTHER_THREAT = 10014
    MOVE_TO_ENEMY = 10050
    MOVE_TO_OWN = 10053
    MOVE_TO_OWN_LISTED = 10054
    MOVE_TO_FAR_ENEMY = 10056
    MOVE_TO_FAR_OWN_LISTED = 10060
    AREA_GUARD = 10100
    WAIT_AMMO = 10101
    BOARD = 10103
    MOVE_DISTANCE = 12001
    MOVE_END = 12002
    REWARD = 14000
    WEIGHT_UP = 14001
    WEIGHT_DOWN = 14002
    TIMEOUT = 16001
    TIMEOUT_STOP = 16002
    SKIP_CHANCE = 16003
    PICK_SCRIPT = 16004
    RETURN_SCRIPT = 16005


# A Phobos attack action repeats until its class is gone; the next
# number is the same attack ended by the first kill a member makes.
ONCE: Final[int] = 1
HUNT_MISSION: Final[int] = 15
UNLOAD_KEEP_PASSENGERS: Final[int] = 2  # lose transports, keep units
UNLOAD_KEEP_ALL: Final[int] = 0  # transports and units stay in the team
# Vanilla 46 and 47 take a building type's index, and in the high word
# which of the enemy's to choose: this is the nearest.
NEAREST: Final[int] = 2 << 16
ALL_ARRIVE: Final[int] = 2  # Phobos 12002: every member arrives
# Caps `TEAM_CAST` triplets so scripts stay below YR's 50-line limit.
CAST_GROUPS_MAX: Final[int] = 6

# Seconds: how long a team stages, fights at its staging point, waits
# on its magazines, and holds between steps.
STAGE_TIMEOUT: Final[int] = 90
STAGE_FIGHT: Final[int] = 15
REARM_TIMEOUT: Final[int] = 35
PUSH_PAUSE: Final[int] = 8
ARRIVAL_FIGHT: Final[int] = 8
CAST_TIMEOUT: Final[int] = 10
CLOSER_TIMEOUT: Final[int] = 60
FLANK_TIMEOUT: Final[int] = 150
SAIL_TIMEOUT: Final[int] = 180
# Seconds: how long a first objective may take before the team moves
# on. A team alive at its end has done its job (the mark follows it).
BREAK_IN: Final[int] = 100
STRIKE_WINDOW: Final[int] = 60
HUNT_PROOF: Final[int] = 120
RAID_PROOF: Final[int] = 150
SORTIE_WINDOW: Final[int] = 90
# Seconds: guards, patrols and the teams that answer threats.
WATCH_SECONDS: Final[int] = 60
STAND_SECONDS: Final[int] = 600
PATROL_STOP: Final[int] = 30
SENTRY_STOP: Final[int] = 20
COUNTER_PAUSE: Final[int] = 10
ALERT_PAUSE: Final[int] = 20
QRF_TIMEOUT: Final[int] = 45
ESCORT_TIMEOUT: Final[int] = 90
ESCORT_STOP: Final[int] = 30
# Seconds and tries: agents.
AGENT_TIMEOUT: Final[int] = 120
AGENT_RETRY: Final[int] = 30
AGENT_TRIES: Final[int] = 3
# Rounds.
ALERT_SWEEPS: Final[int] = 6
QRF_SWEEPS: Final[int] = 4
ESCORT_STOPS: Final[int] = 6
# Cells. Ares: 53,n gathers n cells nearer the enemy's base than its
# safe distance when negative.
FLANK_DISTANCE: Final[int] = 6
DROP_DISTANCE: Final[int] = 4
CLOSER_OFFSET: Final[int] = -10
# Percentages and trigger weights.
CERTAIN: Final[int] = 100
SPY_SKIP_PERCENT: Final[int] = 30
KILL_REWARD: Final[int] = 10
BONUS_WEIGHT: Final[int] = 8


@final
@dataclass(frozen=True, slots=True)
class Script:
    """A tactical `ScriptType` specification before country suffixing.

    Attributes:
        code: Unique integer code (`MNTSC<code>`).
        name: Base display name.
        lines: Ordered `(action, argument)` pairs.
    """

    code: int
    name: str
    lines: Lines

    @property
    def casts(self) -> bool:
        """Whether any line fires a country's team superweapon."""
        return any(action == Action.TEAM_CAST for action, _ in self.lines)

    @property
    def playbooks(self) -> frozenset[int]:
        """The `[AIScriptsList]` indices its lines pick scripts from."""
        return frozenset(
            argument for action, argument in self.lines if action == Action.PICK_SCRIPT
        )

    @property
    def is_measured(self) -> bool:
        """Whether the script marks success or updates weight."""
        told = {
            Action.SUCCESS,
            Action.REWARD,
            Action.WEIGHT_UP,
            Action.WEIGHT_DOWN,
        }
        return any(action in told for action, _ in self.lines)


# --- Lines -----------------------------------------------------------
#
# The engine's action numbers appear here only; the tactics are written
# in these words.

REGROUP: Final[Line] = (Action.REGROUP_AT_BASE, 0)
SUCCESS: Final[Line] = (Action.SUCCESS, 0)
HUNT: Final[Line] = (Action.MISSION, HUNT_MISSION)
DEPLOY: Final[Line] = (Action.DEPLOY, 0)
LOAD: Final[Line] = (Action.LOAD, 0)
BOARD: Final[Line] = (Action.BOARD, 0)
WAIT_AMMO: Final[Line] = (Action.WAIT_AMMO, 0)
UNLOAD: Final[Line] = (Action.UNLOAD, UNLOAD_KEEP_PASSENGERS)
DISMOUNT: Final[Line] = (Action.UNLOAD, UNLOAD_KEEP_ALL)
ALL_MUST_ARRIVE: Final[Line] = (Action.MOVE_END, ALL_ARRIVE)
TAKE_VEHICLES: Final[Line] = (Action.TAKE_VEHICLES, 0)
RETURN_SCRIPT: Final[Line] = (Action.RETURN_SCRIPT, 0)


def attack(quarry: Quarry) -> Line:
    """Vanilla attack, until nothing of the class is left."""
    return (Action.ATTACK, quarry)


class Strike(Protocol):
    """A Phobos attack line on a class, to its end or to one kill."""

    def __call__(self, target: int, *, once: bool = False) -> Line:
        """Return `(action, target)`, ended by one kill when `once`."""


def strike(target: int, *, once: bool = False) -> Line:
    """Phobos attack on the nearest of a class."""
    return (Action.STRIKE + ONCE * once, target)


def strike_farther(target: int, *, once: bool = False) -> Line:
    """Phobos attack on the farthest of a class."""
    return (Action.STRIKE_FARTHER + ONCE * once, target)


def strike_threat(target: int, *, once: bool = False) -> Line:
    """Phobos attack on the nearest, most threatening of a class."""
    return (Action.STRIKE_THREAT + ONCE * once, target)


def strike_farther_threat(target: int, *, once: bool = False) -> Line:
    """Phobos attack on the farthest, most threatening of a class."""
    return (Action.STRIKE_FARTHER_THREAT + ONCE * once, target)


def strike_listed(target: int, *, once: bool = False) -> Line:
    """Phobos attack on an `[AITargetTypes]` list, by its index."""
    return (Action.STRIKE_LISTED + ONCE * once, target)


def guard(seconds: int) -> Line:
    """Phobos Area Guard: every member picks its own targets."""
    return (Action.AREA_GUARD, seconds)


def gather(offset: int = 0) -> Line:
    """Vanilla gathering outside the enemy base, nearer if negative."""
    return (Action.GATHER_AT_ENEMY, offset)


def jump(line: int) -> Line:
    """Vanilla jump to a line, counted from 1."""
    return (Action.JUMP, line)


def timed(seconds: int, *lines: Line) -> Lines:
    """Lines that end after a time at most (Phobos 16001, 16002).

    Phobos moves and attacks have no timeout of their own.
    """
    return ((Action.TIMEOUT, seconds), *lines, (Action.TIMEOUT_STOP, 0))


def proven(seconds: int, *lines: Line) -> Lines:
    """A first objective under a clock, then the success mark."""
    return (*timed(seconds, *lines), SUCCESS)


def first_kill(strike: Strike, target: int) -> Lines:
    """One kill of a class under a clock, the mark, then the rest.

    The clock covers the way there: a team that has made its kill, or
    is still alive when the clock runs out, has got in. A line that
    finds nothing of the class ends at once, mark and all, so this is
    for a class the trigger's gate says the enemy has.
    """
    return (*proven(RAID_PROOF, strike(target, once=True)), strike(target))


def rearm(seconds: int = REARM_TIMEOUT) -> Lines:
    """Wait for every magazine to fill, under a clock (Phobos 10101)."""
    return timed(seconds, WAIT_AMMO)


def cast_groups(groups: tuple[int, ...]) -> Lines:
    """Cast each team-cast superweapon group at the team.

    Ares's action 55 waits while a superweapon of the group is almost
    charged (`AIMinorSuperReadyPercent`), so each cast runs under a
    timeout; a group the house lacks or has far from charged is
    skipped.
    """
    return tuple(
        line
        for group in groups[:CAST_GROUPS_MAX]
        for line in timed(CAST_TIMEOUT, (Action.TEAM_CAST, group))
    )


def tries(*attempt: Line) -> Lines:
    """An agent's attempt, made a few times with a wait between.

    Then the team ends and its agents are free for the next team that
    wants them. A team that waited for ever held a place under the team
    cap; one that ended at once was raised again on the next roll.
    """
    again = (*attempt, guard(AGENT_RETRY)) * (AGENT_TRIES - 1)
    return (*again, *attempt)


# A mutable builder: a branch's jump is counted from the lines so far.
@final
@dataclass(slots=True)
class Draft:
    """A script under construction, with random branches.

    Phobos 16003 skips the next line with a chance; when that line is a
    vanilla jump over a block, the block runs with that chance. Each
    team rolls for itself, so no two waves need take the same road.
    """

    lines: list[Line] = field(default_factory=list)

    def then(self, *lines: Line) -> Draft:
        """Append lines."""
        self.lines.extend(lines)
        return self

    def maybe(self, percent: int, *block: Line) -> Draft:
        """Run a block with a chance in percent.

        No chance leaves the block out, and a certain one the roll.
        """
        if percent <= 0:
            return self
        if percent >= CERTAIN:
            return self.then(*block)
        after = len(self.lines) + 2 + len(block)
        return self.then(
            (Action.SKIP_CHANCE, percent),
            jump(after + 1),
            *block,
        )

    def either(self, percent: int, first: Lines, second: Lines) -> Draft:
        """Run `first` with a chance in percent, else `second`."""
        second_at = len(self.lines) + 2 + len(first) + 1
        end = second_at + len(second)
        return self.then(
            (Action.SKIP_CHANCE, percent),
            jump(second_at + 1),
            *first,
            jump(end + 1),
            *second,
        )

    def gather(self, *, closer: int) -> Draft:
        """Gather outside the enemy base, and with a chance nearer."""
        return self.then(*timed(STAGE_TIMEOUT, gather())).maybe(
            closer, *timed(CLOSER_TIMEOUT, gather(CLOSER_OFFSET))
        )

    def done(self) -> Lines:
        """The finished lines."""
        return tuple(self.lines)


def stage(*, closer: int) -> Draft:
    """Conscript, then gather outside the enemy base."""
    return Draft().then(REGROUP).gather(closer=closer)


MOP_UP: Final[Lines] = (attack(Quarry.ANYTHING),)


def push() -> Lines:
    """Break the defences, hold a moment inside, then raze the base."""
    return (
        *timed(BREAK_IN, attack(Quarry.DEFENSES)),
        guard(PUSH_PAUSE),
        SUCCESS,
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )


def wreck_building(index: int) -> Lines:
    """Wreck the enemy's nearest building of a type, then the rest.

    Vanilla lines, which name the building by its index among the
    building types, as MO's own answers to a superweapon do.
    """
    return (
        *proven(RAID_PROOF, (Action.ATTACK_BUILDING, NEAREST | index)),
        attack(Quarry.STRUCTURES),
        *MOP_UP,
    )


def post_lines(target: Target) -> Lines:
    """Stand by the house's nearest building or unit of a class.

    For good: a house with none of the class yet holds where it is, and
    a team posted to a class that moves follows it at each round.
    """
    return ((Action.MOVE_TO_OWN, target), guard(WATCH_SECONDS), jump(1))
