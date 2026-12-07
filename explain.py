"""'Why this match' and intro draft. AI wording when available, templates otherwise."""
import ai
import catalog

AREA_WORDS = {1.0: "in the same zone", 0.6: "in a nearby zone", 0.3: "a couple of zones away", 0.1: "far away"}


def _facts(need, offer, parts):
    asked = bool(need["slots"])
    shared = sorted(set(need["slots"].split(",")) & set(offer["slots"].split(",")) - {""})
    return {"needed_skill": catalog.SKILLS[need["skill_id"]]["label_en"],
            "offered_skill": catalog.SKILLS[offer["skill_id"]]["label_en"],
            "same_skill": parts["skill"] == 1.0,
            "skill_linked": parts["skill"] > 0,
            "needer_gave_times": asked,
            "shared_slots": [catalog.SLOTS[s] for s in shared],
            "distance": AREA_WORDS[parts["area"]],
            "score_parts": {"skill": parts["skill"], "time": parts["time"], "area": parts["area"]}}


def _template_why(f):
    skill = ("offers exactly this skill" if f["same_skill"]
             else f"offers a related skill ({f['offered_skill']})" if f["skill_linked"]
             else "is a partner organisation that handles high-risk repairs")
    when = (f"Both are free {', '.join(f['shared_slots']).lower()}" if f["shared_slots"]
            else "No shared time slot yet")
    return f"{skill.capitalize()}. {when}, and they are {f['distance']}."


def _template_intro(f, need, offer):
    place = "a public place or a Repair Café"
    return (f"Hello {offer['first_name']}, I would like help with {f['needed_skill'].lower()}. "
            f"Could we meet at {place} in the daytime? Thank you.")


def why_and_intro(need, offer, parts):
    f = _facts(need, offer, parts)
    why = ai.explain_match(f) or _template_why(f)
    intro = ai.draft_intro(dict(f, helper_name=offer["first_name"])) or _template_intro(f, need, offer)
    return why, intro
