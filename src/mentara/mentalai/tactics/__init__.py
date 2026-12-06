"""The Mental AI's tactics: what each kind of team does.

A tactic is a `Script`, written by a function of the module that
mirrors the family that fields it (`tactics.assault` for
`families.assault`, and so on); `_script` holds the words they are all
written in. Families reach every tactic through this package.

How a team fights, from the Phobos v0.5-alpha2 and YR sources:

- Phobos attack actions (`10000`..`10049`) give every member the
  leader's target each frame, so mixed teams stage with vanilla moves,
  fight in Phobos Area Guard (`10100`, where each member picks its own
  target) and push on vanilla `0,q` quarries. Phobos attack lines
  serve single-role hunters, pure raids, bombers and agents.
- A team is scoped to the house's chosen enemy by its TeamType's
  `OnlyTargetHouseEnemy` (`Doctrine.FLANK`, `COUNTER`, `SURGICAL`),
  not by Phobos `14004`, which sets it for every team of the house
  and leaks if the team that set it dies.
- Phobos `[AIScriptsList]` with `16004` (`PickRandomScript`) and
  `16005` (`JumpBackToPreviousScript`) lets a wave run one of several
  sub-playbooks without passing the 50-line `ScriptType` limit.
- Phobos `10101` (`WaitUntilFullAmmo`), under a `16001`/`16002`
  clock, lets magazine-fed guns reload before they engage.
- A trigger learns (gamemd 0x6E8DE0) from `49,0`, which marks the end
  of a team's first objective, and from Phobos `14000` (a weight
  paid on a kill) and `14001` (a weight paid at once).
"""

from mentara.mentalai.tactics._script import (
    Line,
    Lines,
    Quarry,
    Script,
    ScriptCode,
    Target,
)
from mentara.mentalai.tactics.air import (
    air_cover,
    air_intercept,
    air_strike,
    air_support,
    miner_hunt,
)
from mentara.mentalai.tactics.assault import (
    OPENING_PLAYBOOKS,
    boost_assault,
    chrono_assault,
    direct_assault,
    flank_assault,
    fortress_breaker,
    hunt_assault,
    iron_curtain_assault,
    playbook_assault,
    siege_assault,
    turtle_bypass,
    urban_sweep,
)
from mentara.mentalai.tactics.counters import (
    air_snipe,
    counter_hunt,
    mcv_redeployment,
    psionic_hunt,
    superweapon_snipe,
    tech_decapitation,
)
from mentara.mentalai.tactics.covert import (
    battle_bunker_garrison,
    bio_reactor_garrison,
    bridge_repair,
    building_infiltration,
    civilian_garrison,
    tank_bunker_garrison,
    tech_capture,
    vehicle_hijack,
)
from mentara.mentalai.tactics.defense import (
    base_patrol,
    base_watch,
    building_post,
    miner_guard,
    rapid_response,
    sentry_patrol,
    sky_guard,
    tech_guard,
)
from mentara.mentalai.tactics.expedition import (
    hero_drop,
    sea_landing,
    temporal_strike,
    transport_drop,
    transport_rush,
    tunnel_rush,
)
from mentara.mentalai.tactics.naval import (
    amphibious_raid,
    naval_bombardment,
    naval_hunt,
    naval_line,
)
from mentara.mentalai.tactics.raids import (
    RAID_PLAYBOOKS,
    adaptive_raid,
    anti_boom_raid,
    blitz_raid,
    economy_raid,
    feint_raid,
    power_raid,
    sead_generator,
    sead_inhibitor,
    stealth_raid,
)
from mentara.mentalai.tactics.roster import (
    curtain_charge,
    forward_deployment,
    home_emplacement,
    mechanised_assault,
    mounted_assault,
    sabotage_raid,
    suicide_charge,
    yard_decapitation,
)
from mentara.mentalai.tactics.specialists import (
    psychic_assault,
    psychic_post,
    support_escort,
)

__all__ = [
    "OPENING_PLAYBOOKS",
    "RAID_PLAYBOOKS",
    "Line",
    "Lines",
    "Quarry",
    "Script",
    "ScriptCode",
    "Target",
    "adaptive_raid",
    "air_cover",
    "air_intercept",
    "air_snipe",
    "air_strike",
    "air_support",
    "amphibious_raid",
    "anti_boom_raid",
    "base_patrol",
    "base_watch",
    "battle_bunker_garrison",
    "bio_reactor_garrison",
    "blitz_raid",
    "boost_assault",
    "bridge_repair",
    "building_infiltration",
    "building_post",
    "chrono_assault",
    "civilian_garrison",
    "counter_hunt",
    "curtain_charge",
    "direct_assault",
    "economy_raid",
    "feint_raid",
    "flank_assault",
    "fortress_breaker",
    "forward_deployment",
    "hero_drop",
    "home_emplacement",
    "hunt_assault",
    "iron_curtain_assault",
    "mcv_redeployment",
    "mechanised_assault",
    "miner_guard",
    "miner_hunt",
    "mounted_assault",
    "naval_bombardment",
    "naval_hunt",
    "naval_line",
    "playbook_assault",
    "power_raid",
    "psionic_hunt",
    "psychic_assault",
    "psychic_post",
    "rapid_response",
    "sabotage_raid",
    "sea_landing",
    "sead_generator",
    "sead_inhibitor",
    "sentry_patrol",
    "siege_assault",
    "sky_guard",
    "stealth_raid",
    "suicide_charge",
    "superweapon_snipe",
    "support_escort",
    "tank_bunker_garrison",
    "tech_capture",
    "tech_decapitation",
    "tech_guard",
    "temporal_strike",
    "transport_drop",
    "transport_rush",
    "tunnel_rush",
    "turtle_bypass",
    "urban_sweep",
    "vehicle_hijack",
    "yard_decapitation",
]
