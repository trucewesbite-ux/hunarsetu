import db
import matching
import rules


def need(skill="small_electronics_repair", zone="zone_a", slots="we_afternoon"):
    return {"id": 0, "skill_id": skill, "locality_id": zone, "slots": slots, "languages": "hi,en"}


def offer(skill, zone="zone_a", slots="we_afternoon"):
    return {"skill_id": skill, "locality_id": zone, "slots": slots, "languages": "hi"}


def test_exact_skill_beats_related():
    n = need()
    assert matching.score_pair(n, offer("small_electronics_repair"))["score"] > \
           matching.score_pair(n, offer("appliance_repair_mains"))["score"]


def test_time_overlap_changes_score():
    n = need()
    assert matching.score_pair(n, offer("small_electronics_repair"))["score"] > \
           matching.score_pair(n, offer("small_electronics_repair", slots="wd_morning"))["score"]


def test_same_zone_beats_far_zone():
    n = need()
    assert matching.score_pair(n, offer("small_electronics_repair", zone="zone_a"))["area"] == 1.0
    assert matching.score_pair(n, offer("small_electronics_repair", zone="zone_c"))["area"] == 0.3
    assert matching.score_pair(n, offer("small_electronics_repair", zone="zone_a"))["score"] > \
           matching.score_pair(n, offer("small_electronics_repair", zone="zone_c"))["score"]


def test_no_slots_gives_half_time_score():
    assert matching.score_pair(need(slots=""), offer("small_electronics_repair"))["time"] == 0.5


def test_unrelated_skill_never_appears():
    n = db.one("SELECT * FROM profiles WHERE skill_id='bicycle_repair' AND role='need'")
    found = matching.find_matches(n, "NORMAL")
    assert found and all(o["skill_id"] == "bicycle_repair" for o, _ in found)


def test_need_with_no_match_is_empty():
    n = db.one("SELECT * FROM profiles WHERE skill_id='umbrella_repair'")
    assert matching.find_matches(n, "NORMAL") == []


def test_high_risk_need_returns_only_partners():
    n = need("gas_appliance_repair")
    found = matching.find_matches(n, "ROUTE_PARTNER")
    assert found and all(o["is_org"] and o["handles_high_risk"] for o, _ in found)


def test_individual_high_risk_offer_never_listed():
    n = need("appliance_repair_mains")
    names = [o["first_name"] for o, _ in matching.find_matches(n, "NORMAL")]
    assert "Vikram" not in names


def test_reverse_view_lists_needs():
    o = db.one("SELECT * FROM profiles WHERE first_name='Suresh'")
    assert [n["first_name"] for n, _ in matching.reverse_view(o)] == ["Pankaj"]
