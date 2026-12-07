"""Swap counts and estimated waste kept out. Estimates use illustrative assumptions, never measured data."""
import catalog
import db


def summary():
    rows = db.query(
        "SELECT n.id AS need_pid, n.skill_id FROM matches m JOIN profiles n ON n.id = m.need_id "
        "WHERE m.status = 'confirmed'")
    groups = catalog.IMPACT["groups"]
    by_category, total_kg = {}, 0.0
    for r in rows:
        skill = catalog.SKILLS[r["skill_id"]]
        kg = groups[skill["impact_group"]]["kg_per_swap"]
        cat = by_category.setdefault(skill["category"], {"category": skill["category"], "swaps": 0, "kg": 0.0})
        cat["swaps"] += 1
        cat["kg"] = round(cat["kg"] + kg, 2)
        total_kg += kg
    return {"swaps": len(rows), "people_trained": len({r["need_pid"] for r in rows}),
            "kg_estimate": round(total_kg, 2), "by_category": sorted(by_category.values(), key=lambda c: c["category"]),
            "label": "Estimate, based on illustrative assumptions",
            "status": catalog.IMPACT["status"],
            "assumptions": [{"group": g, **v} for g, v in groups.items()]}
