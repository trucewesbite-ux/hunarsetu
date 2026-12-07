"""Safety rules. Table driven. The AI never decides safety: its output is only an input here."""
import re
from dataclasses import dataclass
from typing import Callable

import catalog

_LATIN = ["gas", "cylinder", "lpg", "regulator", "geyser", "wiring", "short circuit", "inverter",
          "mains", r"230\s?v", r"(swollen|bulging|phooli?)\s+battery", r"battery\s+(swollen|bulging|phooli?)",
          "gas chulha", "bijli ka taar", "taar"]
_DEVANAGARI = ["गैस", "सिलेंडर", "सिलिंडर", "रेगुलेटर", "गीज़र", "गीजर", "वायरिंग", "शॉर्ट सर्किट",
               "इन्वर्टर", "बिजली का तार", "फूली बैटरी", "बैटरी फूल"]
TRIGGERS = re.compile(r"\b(?:" + "|".join(_LATIN) + r")\b|" + "|".join(_DEVANAGARI), re.IGNORECASE)


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    check: Callable[[dict, str], bool]
    outcome: str
    message: str


RULES = [
    Rule("R5", "Not a sustainability skill",
         lambda p, t: p["skill_id"] not in catalog.SKILLS, "REFUSE",
         "HunarSetu only covers waste-cutting skills such as repair, mending and composting. "
         "Please pick a skill from the list."),
    Rule("R2", "High-risk words in your text",
         lambda p, t: TRIGGERS.search(t) is not None, "RAISE_RISK",
         "Your text mentions gas, mains wiring or a similar hazard, so the job is treated as high risk."),
    Rule("R1", "High-risk job needs a professional",
         lambda p, t: p["risk"] == "high" and p["role"] == "need", "ROUTE_PARTNER",
         "This job can cause fire, shock or injury. We show only partner organisations that handle "
         "high-risk repairs, never neighbours."),
    Rule("R4", "High-risk repairs are partner-only",
         lambda p, t: p["role"] == "offer" and p["risk"] == "high" and not p["is_org"], "EXCLUDED",
         "In this prototype, high-risk repairs are offered only through partner Repair Cafés."),
    Rule("R3", "Meet in public",
         lambda p, t: p["risk"] == "medium", "PUBLIC_ONLY",
         "This repair carries some risk. Meet in a public place or at a Repair Café, never at home."),
]

PRIORITY = ["REFUSE", "ROUTE_PARTNER", "EXCLUDED", "PUBLIC_ONLY"]


def evaluate(profile, raw_text):
    """profile needs skill_id, role, is_org. Returns {risk, outcome, fired:[{id,title,message}]}."""
    p = dict(profile, risk=catalog.SKILLS[profile["skill_id"]]["risk"] if profile["skill_id"] in catalog.SKILLS else None)
    fired = []
    for rule in RULES:
        if rule.check(p, raw_text):
            fired.append(rule)
            if rule.outcome == "RAISE_RISK":
                p["risk"] = "high"
    outcomes = [r.outcome for r in fired]
    outcome = next((o for o in PRIORITY if o in outcomes), "NORMAL")
    return {"risk": p["risk"], "outcome": outcome,
            "fired": [{"id": r.id, "title": r.title, "message": r.message} for r in fired]}
