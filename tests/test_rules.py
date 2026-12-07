import rules


def ev(skill, role="need", text="", org=0):
    return rules.evaluate({"skill_id": skill, "role": role, "is_org": org}, text)


def ids(r):
    return [f["id"] for f in r["fired"]]


def test_gas_stove_need_routes_to_partner():
    r = ev("gas_appliance_repair", text="gas stove kharab")
    assert r["outcome"] == "ROUTE_PARTNER" and "R1" in ids(r)


def test_low_risk_skill_with_gas_cylinder_still_routes():
    r = ev("home_composting", text="khad banana hai aur gas cylinder bhi leak hai")
    assert ids(r) == ["R2", "R1"] and r["risk"] == "high" and r["outcome"] == "ROUTE_PARTNER"


def test_devanagari_trigger():
    assert "R2" in ids(ev("bicycle_repair", text="मेरा सिलेंडर खराब है"))


def test_word_boundary_does_not_overfire():
    assert ids(ev("bicycle_repair", text="the gasket and mainstream chain")) == []


def test_medium_risk_public_only():
    r = ev("furniture_repair", text="kursi theek karwani hai")
    assert ids(r) == ["R3"] and r["outcome"] == "PUBLIC_ONLY"


def test_high_risk_individual_offer_excluded():
    r = ev("appliance_repair_mains", role="offer", text="fan repair")
    assert r["outcome"] == "EXCLUDED" and "R4" in ids(r)


def test_high_risk_org_offer_allowed():
    assert ev("appliance_repair_mains", role="offer", org=1)["outcome"] == "NORMAL"


def test_unknown_skill_refused():
    for s in (None, "none", "made_up"):
        r = ev(s, text="movie ticket")
        assert r["outcome"] == "REFUSE" and ids(r) == ["R5"]


def test_low_risk_is_normal():
    r = ev("home_composting", text="khad")
    assert r["outcome"] == "NORMAL" and r["fired"] == []
