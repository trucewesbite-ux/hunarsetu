import app
import catalog
import db
import impact


def _match(need_name, offer_name, status):
    n = db.one("SELECT id FROM profiles WHERE first_name=?", (need_name,))["id"]
    o = db.one("SELECT id FROM profiles WHERE first_name=?", (offer_name,))["id"]
    return db.execute("INSERT INTO matches (need_id, offer_id, score, breakdown_json, status) VALUES (?,?,0.5,'{}',?)",
                      (n, o, status))


def test_only_confirmed_swaps_count():
    _match("Divya", "Neha", "confirmed")
    _match("Pankaj", "Suresh", "declined")
    _match("Sheela", "Lata", "suggested")
    s = impact.summary()
    assert s["swaps"] == 1 and s["people_trained"] == 1
    assert s["kg_estimate"] == catalog.IMPACT["groups"]["small_electronics"]["kg_per_swap"]
    assert "Estimate" in s["label"]


def test_swap_counted_once_even_if_accepted_twice():
    client = app.app.test_client()
    mid = _match("Sheela", "Lata", "suggested")
    for side in ("need", "offer", "need", "offer"):
        client.post(f"/api/matches/{mid}/accept", json={"side": side})
    assert impact.summary()["swaps"] == 1
    assert impact.summary()["kg_estimate"] == catalog.IMPACT["groups"]["composting"]["kg_per_swap"]
