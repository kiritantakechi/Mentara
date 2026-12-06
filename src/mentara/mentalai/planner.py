"""Assemble the complete `AIPlan` across all countries and families.

Assigns deterministic `MNT{TF|SC|TT|TR}<number><code>-G` identifiers,
deduplicates shared vs country-casting scripts, links Phobos
`[AITargetTypes]` and `[AIScriptsList]` pools, and enforces engine
length and line-count limits.
"""

from dataclasses import dataclass, field
from typing import Final, final
lazy from collections.abc import Iterable, Mapping

from mentara.mentalai.families import FAMILIES, PlanContext, leftovers
from mentara.mentalai.handling import stand_offs
from mentara.mentalai.model import (
    AIPlan,
    Call,
    Order,
    ScriptType,
    Squad,
    TaskForce,
    TeamType,
    Trigger,
)
lazy from mentara.mentalai.catalog import Catalog, Country
lazy from mentara.mentalai.tactics import Script

__all__ = ["plan_ai"]

_ID_LENGTH_MAX: Final[int] = 24
_SCRIPT_LINES_MAX: Final[int] = 50


@final
@dataclass(frozen=True, slots=True)
class _CountryCode:
    """Two-letter ID suffix and human-readable label for a country."""

    code: str
    label: str

    @classmethod
    def of(cls, country: Country) -> _CountryCode:
        known = _COUNTRY_CODES.get(country.id.lower())
        return known or cls(country.id[:2].upper(), country.id)


# Display names for MO's 12 skirmish countries (`overlays/README.md`).
_COUNTRY_CODES: Final[frozendict[str, _CountryCode]] = frozendict(
    {
        "unitedstates": _CountryCode("US", "USA"),
        "europeans": _CountryCode("EU", "Euro"),
        "pacific": _CountryCode("PA", "Pacific"),
        "ussr": _CountryCode("RU", "Russia"),
        "latin": _CountryCode("LA", "Latin"),
        "chinese": _CountryCode("CH", "China"),
        "psicorps": _CountryCode("PC", "PsiCorps"),
        "scorpioncell": _CountryCode("SC", "Scorpion"),
        "headquaters": _CountryCode("HQ", "HQ"),
        "guild1": _CountryCode("HA", "Haihead"),
        "guild2": _CountryCode("CO", "Coronia"),
        "guild3": _CountryCode("LB", "Last Bastion"),
    }
)


def plan_ai(catalog: Catalog) -> AIPlan:
    """Build every TaskForce, ScriptType, TeamType, Trigger and list.

    Args:
        catalog: Parsed units and playable countries from rules data.

    Returns:
        Complete, validated `AIPlan` in deterministic emission order.

    Raises:
        ValueError: If any ID exceeds 24 characters, any script exceeds
            50 lines, or any squad/trigger/script number collides.
    """
    context = PlanContext.build(catalog)
    builder = _PlanBuilder()
    for country in catalog.countries:
        orders = [order for family in FAMILIES for order in family(context, country)]
        used = frozenset(
            member.unit.id
            for order in orders
            if isinstance(order, Squad)
            for member in order.members
        )
        orders.extend(leftovers(context, country, used))
        builder.add_country(country, orders)
    return builder.build(
        tuple(context.target_lists),
        stand_offs(catalog),
        tuple(context.script_lists),
    )


# Mutable accumulator collecting INI objects across countries in order.
@final
@dataclass(slots=True)
class _PlanBuilder:
    task_forces: list[TaskForce] = field(default_factory=list)
    teams: list[TeamType] = field(default_factory=list)
    triggers: list[Trigger] = field(default_factory=list)
    scripts: dict[str, ScriptType] = field(default_factory=dict)
    leadership: dict[str, int] = field(default_factory=dict)
    docked: set[str] = field(default_factory=set)
    playbooks: set[int] = field(default_factory=set)

    def build(
        self,
        target_lists: tuple[tuple[str, ...], ...],
        stand_offs: Mapping[str, float],
        script_lists: tuple[tuple[Script, ...], ...] = (),
    ) -> AIPlan:
        emitted_lists = self._register_script_lists(script_lists)
        return AIPlan(
            task_forces=tuple(self.task_forces),
            scripts=tuple(sorted(self.scripts.values(), key=lambda s: s.id)),
            teams=tuple(self.teams),
            triggers=tuple(self.triggers),
            leadership=frozendict(sorted(self.leadership.items())),
            docked=frozenset(self.docked),
            target_lists=target_lists,
            stand_offs=stand_offs,
            script_lists=emitted_lists,
        )

    def _register_script_lists(
        self, lists: tuple[tuple[Script, ...], ...]
    ) -> tuple[tuple[str, ...], ...]:
        """Register the `[AIScriptsList]` pools some script picks from.

        With no script picking from any, none is emitted.

        Raises:
            ValueError: If a script picks from a list no family
                registered, or a listed script casts a superweapon (a
                list is shared by every country).
        """
        if not self.playbooks:
            return ()
        missing = sorted(index for index in self.playbooks if index >= len(lists))
        if missing:
            msg = f"scripts pick from AIScriptsList {missing}, which no family lists"
            raise ValueError(msg)
        shared = _CountryCode("", "")
        out: list[tuple[str, ...]] = []
        for group in lists:
            ids: list[str] = []
            for script in group:
                if script.casts:
                    msg = f"AIScriptsList script {script.code} cannot cast"
                    raise ValueError(msg)
                ids.append(self._add_script(shared, script))
            out.append(tuple(ids))
        return tuple(out)

    def add_country(self, country: Country, orders: Iterable[Order]) -> None:
        naming = _CountryCode.of(country)
        squads: dict[int, Squad] = {}
        calls: list[Call] = []
        for order in orders:
            if isinstance(order, Call):
                calls.append(order)
            elif order.number in squads:
                msg = f"{country.id} has two squads numbered {order.number}"
                raise ValueError(msg)
            else:
                squads[order.number] = order
        calls = [call for call in calls if _referenced_squads(call) <= squads.keys()]
        raised = sorted(frozenset[int]().union(*map(_referenced_squads, calls)))
        teams = {number: self._add_squad(naming, squads[number]) for number in raised}
        seen: set[int] = set()
        for call in calls:
            if call.number in seen:
                msg = f"{country.id} has two triggers numbered {call.number}"
                raise ValueError(msg)
            seen.add(call.number)
            lead = teams[call.squad]
            if call.support is not None:
                if call.number in squads:
                    msg = f"{country.id}: call {call.number} collides with a squad ID"
                    raise ValueError(msg)
                lead = self._add_combo_lead(naming, call, lead)
            self.triggers.append(
                Trigger(
                    id=_identifier("TR", call.number, naming.code),
                    name=f"{naming.label} - Mental {call.label}",
                    team=lead.id,
                    support=None if call.support is None else teams[call.support].id,
                    country=country.id,
                    side=country.side,
                    gate=call.gate,
                    weight=call.weight,
                    base_defense=lead.conduct.base_defense,
                    steady=not squads[call.squad].script.is_measured,
                )
            )

    def _add_squad(self, naming: _CountryCode, squad: Squad) -> TeamType:
        members = tuple((member.count, member.unit.id) for member in squad.members)
        task_force = TaskForce(
            id=_identifier("TF", squad.number, naming.code),
            name=", ".join(f"{count} {unit}" for count, unit in members),
            members=members,
        )
        team = TeamType(
            id=_identifier("TT", squad.number, naming.code),
            name=f"{naming.label} - Mental {squad.label}",
            task_force=task_force.id,
            script=self._add_script(naming, squad.script),
            teams_max=squad.teams_max,
            conduct=squad.conduct,
        )
        self.task_forces.append(task_force)
        self.teams.append(team)
        for member in squad.members:
            rating = self.leadership.get(member.unit.id, 0)
            self.leadership[member.unit.id] = max(rating, member.rank)
        self.docked |= squad.docked
        return team

    def _add_combo_lead(
        self, naming: _CountryCode, call: Call, squad_team: TeamType
    ) -> TeamType:
        team = TeamType(
            id=_identifier("TT", call.number, naming.code),
            name=f"{naming.label} - Mental {call.label}",
            task_force=squad_team.task_force,
            script=squad_team.script,
            teams_max=squad_team.teams_max,
            conduct=squad_team.conduct,
        )
        self.teams.append(team)
        return team

    def _add_script(self, naming: _CountryCode, script: Script) -> str:
        if len(script.lines) > _SCRIPT_LINES_MAX:
            msg = f"script {script.code} has more than {_SCRIPT_LINES_MAX} lines"
            raise ValueError(msg)
        own = script.casts
        self.playbooks |= script.playbooks
        entry = ScriptType(
            id=_checked(f"MNTSC{script.code}{naming.code if own else ''}-G"),
            name=f"Mental {script.name}" + (f" ({naming.code})" if own else ""),
            lines=script.lines,
        )
        known = self.scripts.setdefault(entry.id, entry)
        if known.lines != entry.lines:
            msg = f"script {entry.id} is built two ways"
            raise ValueError(msg)
        return entry.id


def _referenced_squads(call: Call) -> frozenset[int]:
    return frozenset(
        {call.squad} if call.support is None else {call.squad, call.support}
    )


def _identifier(kind: str, number: int, code: str) -> str:
    return _checked(f"MNT{kind}{number:04d}{code}-G")


def _checked(identifier: str) -> str:
    if len(identifier) > _ID_LENGTH_MAX:
        msg = f"AI ID {identifier!r} is longer than {_ID_LENGTH_MAX} characters"
        raise ValueError(msg)
    return identifier
