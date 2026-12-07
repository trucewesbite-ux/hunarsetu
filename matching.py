"""Scoring and ranking. Plain code decides who is shown, in what order."""
import json

import catalog
import config
import db


def _csv(value):
    return [x for x in value.split(",") if x]


def score_pair(need, offer):
    """Return the three components and the total, or None when the skills are unrelated."""
    fit = catalog.skill_fit(need["skill_id"], offer["skill_id"])
    wanted = set(_csv(need["slots"]))
    time = len(wanted & set(_csv(offer["slots"]))) / len(wanted) if wanted else 0.5
    dist = catalog.zone_distance(need["locality_id"], offer["locality_id"])
    area = {0: 1.0, 1: 0.6, 2: 0.3}.get(dist, 0.1)
    total = config.W_SKILL * fit + config.W_TIME * time + config.W_AREA * area
    return {"skill": fit, "time": round(time, 2), "area": area, "score": round(total, 3)}


def _card(need, offer, parts):
    shared = sorted(set(_csv(need["languages"])) & set(_csv(offer["languages"])))
    return {"parts": parts, "shared_languages": shared, "weak": parts["score"] < config.WEAK_MATCH_BELOW}


def find_matches(need, outcome, limit=5):
    """Ranked offers for a saved need. outcome comes from rules.evaluate."""
    offers = db.query("SELECT * FROM profiles WHERE role='offer' AND NOT (risk='high' AND is_org=0)")
    route = outcome == "ROUTE_PARTNER"
    if route:
        offers = [o for o in offers if o["is_org"] and o["handles_high_risk"]]
    ranked = []
    for offer in offers:
        parts = score_pair(need, offer)
        if parts["skill"] == 0 and not route:
            continue  # unrelated skill never appears among peers
        ranked.append((parts["score"], offer["id"], offer, parts))
    ranked.sort(key=lambda r: (-r[0], r[1]))
    return [(offer, _card(need, offer, parts)) for _, _, offer, parts in ranked[:limit]]


def reverse_view(offer, limit=5):
    """Open needs this offer could help with ('people who could use your skill')."""
    needs = db.query("SELECT * FROM profiles WHERE role='need' AND risk!='high'")
    ranked = []
    for need in needs:
        parts = score_pair(need, offer)
        if parts["skill"] > 0:
            ranked.append((parts["score"], need["id"], need, parts))
    ranked.sort(key=lambda r: (-r[0], r[1]))
    return [(need, _card(need, offer, parts)) for _, _, need, parts in ranked[:limit]]


def ensure_match(need_id, offer_id, card):
    """Create (or update the score of) the match row so it can be accepted later."""
    parts = card["parts"]
    row = db.one("SELECT id FROM matches WHERE need_id=? AND offer_id=?", (need_id, offer_id))
    if row:
        db.execute("UPDATE matches SET score=?, breakdown_json=? WHERE id=?",
                   (parts["score"], json.dumps(parts), row["id"]))
        return row["id"]
    return db.execute("INSERT INTO matches (need_id, offer_id, score, breakdown_json) VALUES (?,?,?,?)",
                      (need_id, offer_id, parts["score"], json.dumps(parts)))
