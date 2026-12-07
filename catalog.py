"""Skills, localities and slots, loaded once from data/*.json."""
import json

import config

SLOTS = {
    "wd_morning": "Weekday morning",
    "wd_evening": "Weekday evening",
    "we_morning": "Weekend morning",
    "we_afternoon": "Weekend afternoon",
    "we_evening": "Weekend evening",
}
ROLES = ("need", "offer")
LEVELS = ("beginner", "intermediate", "expert")
LANGUAGES = ("hi", "en")
ORG_TYPES = ("repair_cafe", "ngo", "school", "professional")


def _load(name):
    with open(config.resource_path(f"data/{name}"), encoding="utf-8") as f:
        return json.load(f)


SKILLS = {s["id"]: s for s in _load("skills.json")}
LOCALITIES = {z["id"]: z for z in _load("localities.json")}
IMPACT = _load("impact_assumptions.json")


def skill_risk(skill_id):
    return SKILLS[skill_id]["risk"]


def skill_fit(need_skill, offer_skill):
    """1.0 same skill, related weight (0.5) if linked either way, else 0."""
    if need_skill == offer_skill:
        return 1.0
    a, b = SKILLS[need_skill]["related"], SKILLS[offer_skill]["related"]
    return a.get(offer_skill) or b.get(need_skill) or 0.0


def zone_distance(a, b):
    za, zb = LOCALITIES[a], LOCALITIES[b]
    return abs(za["x"] - zb["x"]) + abs(za["y"] - zb["y"])


def public_config():
    return {
        "skills": list(SKILLS.values()),
        "localities": list(LOCALITIES.values()),
        "slots": [{"id": k, "label": v} for k, v in SLOTS.items()],
        "impact_status": IMPACT["status"],
    }
