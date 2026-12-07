import pytest

import keyword_parser as k

CASES = [
    ("Mera mixer grinder kharab ho gaya hai", "appliance_repair_mains", "need"),
    ("Main silai aur mending sikha sakti hoon", "tailoring_mending", "offer"),
    ("मुझे गैस स्टोव ठीक कराना है, मदद चाहिए", "gas_appliance_repair", "need"),
    ("ghar par khad banana seekhna hai", "home_composting", "need"),
    ("cycle ka puncture lagana sikha sakta hoon", "bicycle_repair", "offer"),
    ("mere earphones kharab ho gaye hain", "small_electronics_repair", "need"),
    ("मैं सोलर कुकर बनाना सिखा सकता हूँ", "solar_cooking", "offer"),
    ("jhola banana seekhna hai", "cloth_bag_making", "need"),
    ("kitchen garden mein sabzi ugana seekhna hai", "kitchen_gardening", "need"),
    ("नल टपक रहा है, plumber चाहिए", "plumbing_leak_fix", "need"),
]


@pytest.mark.parametrize("text,skill,role", CASES)
def test_skill_and_role(text, skill, role):
    r = k.parse(text)
    assert r["skill_id"] == skill and r["role"] == role and r["source"] == "keyword"


def test_unclear_role_is_null():
    assert k.parse("silai")["role"] is None


def test_off_topic_has_no_skill():
    r = k.parse("mujhe movie ticket chahiye")
    assert r["skill_id"] is None and r["suggestions"] == []


def test_tie_returns_suggestions_not_a_guess():
    r = k.parse("jhola aur silai")
    assert r["skill_id"] is None and set(r["suggestions"]) == {"tailoring_mending", "cloth_bag_making"}


def test_slots_and_defaults():
    r = k.parse("weekend subah cycle puncture chahiye")
    assert r["slots"] == ["we_morning"] and r["level"] == "beginner"
    assert k.parse("cycle repair kar sakta hoon")["level"] == "intermediate"
