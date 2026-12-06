"""The Mental AI's families: who a country fields, and when.

A family reads a country's units and buildings and yields squads and
the triggers that raise them. Each module owns one domain of warfare
and has a module of the same name in `tactics` that writes its
scripts. A family module depends only on `catalog`, `model`, `slots`,
`tactics` and `families._base`: no family imports another.

To add a family: write the function in its domain's module, give its
squads a `Series` block in `_base`, and list it in `FAMILIES` below.
"""

from typing import Final

from mentara.mentalai.families._base import Family, PlanContext
from mentara.mentalai.families.air import air_strikes, interceptors, sorties
from mentara.mentalai.families.assault import (
    fortress_breakers,
    lines,
    playbooks,
    sieges,
    superweapon_assaults,
    urban_sweeps,
)
from mentara.mentalai.families.counters import (
    armor_counters,
    mcv_redeployments,
    opportunities,
    psionic_counters,
    superweapon_counters,
    tech_counters,
)
from mentara.mentalai.families.covert import engineering, espionage, garrisons
from mentara.mentalai.families.defense import base_defense
from mentara.mentalai.families.expedition import (
    drops,
    landings,
    temporal_strikes,
    tunnel_strikes,
)
from mentara.mentalai.families.naval import amphibious_raids, fleets, flotillas
from mentara.mentalai.families.raids import (
    adaptive_raids,
    anti_boom_raids,
    raids,
    sead_strikes,
)
from mentara.mentalai.families.roster import (
    charges,
    deployers,
    heroes,
    leftovers,
    mounted_carriers,
    saboteurs,
)
from mentara.mentalai.families.specialists import (
    companies,
    effect_escorts,
    psychics,
    support_columns,
)

__all__ = ["FAMILIES", "Family", "PlanContext", "leftovers"]

# Ordered sequence in which triggers are emitted per playable country.
FAMILIES: Final[tuple[Family, ...]] = (
    lines,
    playbooks,
    sieges,
    urban_sweeps,
    fortress_breakers,
    superweapon_counters,
    tech_counters,
    raids,
    adaptive_raids,
    sead_strikes,
    anti_boom_raids,
    amphibious_raids,
    tunnel_strikes,
    temporal_strikes,
    air_strikes,
    base_defense,
    psionic_counters,
    engineering,
    garrisons,
    espionage,
    drops,
    landings,
    fleets,
    sorties,
    interceptors,
    flotillas,
    heroes,
    deployers,
    saboteurs,
    mounted_carriers,
    charges,
    psychics,
    companies,
    effect_escorts,
    support_columns,
    superweapon_assaults,
    armor_counters,
    opportunities,
    mcv_redeployments,
)
