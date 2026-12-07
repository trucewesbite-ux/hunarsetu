"""Simulated demo data. Every first name and organisation here is invented."""
from contextlib import closing

import catalog
import db

# first_name, zone, role, skill, slots, text
PEOPLE = [
    ("Kavita", "zone_a", "offer", "tailoring_mending", "wd_evening,we_morning", "Main silai aur kapdon ki mending sikha sakti hoon, weekend subah free hoon"),
    ("Sana", "zone_a", "offer", "clothes_upcycling", "wd_evening", "Purane kapde se naya bag ya cushion cover banana sikha sakti hoon, shaam ko"),
    ("Geeta", "zone_d", "offer", "cloth_bag_making", "we_afternoon", "Main jhola aur thaila silna sikha sakti hoon, weekend dopahar"),
    ("Suresh", "zone_b", "offer", "bicycle_repair", "we_morning,we_afternoon", "Cycle ka puncture aur chain theek kar sakta hoon, weekend ko free"),
    ("Imran", "zone_d", "offer", "bicycle_repair", "wd_evening", "Cycle repair kar sakta hoon, brake aur chain, shaam ko"),
    ("Neha", "zone_a", "offer", "small_electronics_repair", "we_afternoon,we_evening", "Earphones aur charger ka wire theek kar sakti hoon, weekend dopahar shaam"),
    ("Dev", "zone_c", "offer", "small_electronics_repair", "wd_morning", "Phone aur earphone repair sikha sakta hoon, weekday subah"),
    ("Lata", "zone_b", "offer", "home_composting", "wd_morning,we_morning", "Ghar par khad banana sikha sakti hoon, gila kachra se compost, subah"),
    ("Ravi", "zone_e", "offer", "home_composting", "we_morning", "Compost banana sikha sakta hoon, weekend subah"),
    ("Pooja", "zone_f", "offer", "kitchen_gardening", "we_morning", "Kitchen garden mein sabzi aur herbs ugana sikha sakti hoon, weekend subah"),
    ("Arjun", "zone_b", "offer", "terrace_gardening", "we_evening", "Chhat par gamle mein paudhe lagana sikha sakta hoon, weekend shaam"),
    ("Tanvi", "zone_e", "offer", "seed_saving", "we_morning", "Beej bachana aur seed bank banana sikha sakti hoon"),
    ("Mohan", "zone_c", "offer", "furniture_repair", "we_morning", "Kursi aur table ke pair theek kar sakta hoon, weekend subah"),
    ("Zoya", "zone_b", "offer", "plumbing_leak_fix", "we_afternoon", "Nal tapakna aur washer change kar sakti hoon, weekend dopahar"),
    ("Harish", "zone_f", "offer", "solar_cooking", "we_morning", "Solar cooker banana aur use karna sikha sakta hoon"),
    ("Asha", "zone_c", "offer", "shoe_bag_repair", "wd_evening", "Chappal aur bag ki zip theek kar sakti hoon, shaam ko"),
    ("Rohan", "zone_e", "offer", "rainwater_harvesting", "we_morning", "Barish ka pani jama karne ka tareeka sikha sakta hoon"),
    ("Vikram", "zone_a", "offer", "appliance_repair_mains", "we_evening", "Fan aur mixer grinder repair kar sakta hoon, weekend shaam"),
    ("Divya", "zone_a", "need", "small_electronics_repair", "we_afternoon", "Mere earphones kharab ho gaye hain, weekend dopahar theek karwana hai"),
    ("Pankaj", "zone_c", "need", "bicycle_repair", "we_morning", "Cycle ka puncture lagwana hai, weekend subah"),
    ("Sheela", "zone_b", "need", "home_composting", "wd_morning", "Ghar ke kitchen waste se khad banana seekhna hai, subah"),
    ("Omkar", "zone_d", "need", "umbrella_repair", "", "Meri chhatri ki teeli toot gayi hai, chahiye koi theek kar de"),
]

# name, zone, skill, org_type, handles_high_risk, slots, text
ORGS = [
    ("Demo Repair Café", "zone_b", "appliance_repair_mains", "repair_cafe", 1, "we_morning,we_afternoon", "Simulated partner: weekend repair desk for fans, mixers and irons"),
    ("Demo Professional Repairer", "zone_e", "gas_appliance_repair", "professional", 1, "wd_evening,we_morning", "Simulated partner: trained repairer for gas stoves and regulators"),
    ("Demo NGO Volunteers", "zone_c", "small_electronics_repair", "ngo", 0, "we_afternoon", "Simulated partner: volunteers who fix phones and chargers"),
    ("Demo School Eco Club", "zone_a", "waste_segregation_teaching", "school", 0, "wd_morning", "Simulated partner: students teach waste segregation"),
]


def seed():
    """Insert the simulated profiles. Safe to call on an empty database only."""
    sql = ("INSERT INTO profiles (first_name, locality_id, role, skill_id, level, languages, slots, raw_text, "
           "parsed_by, risk, is_org, org_type, handles_high_risk, is_simulated) "
           "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,1)")
    with closing(db.connect()) as con:
        for name, zone, role, skill, slots, text in PEOPLE:
            level = "intermediate" if role == "offer" else "beginner"
            con.execute(sql, (name, zone, role, skill, level, "hi,en", slots, text, "manual",
                              catalog.skill_risk(skill), 0, None, 0))
        for name, zone, skill, org_type, high, slots, text in ORGS:
            con.execute(sql, (name, zone, "offer", skill, "expert", "hi,en", slots, text, "manual",
                              catalog.skill_risk(skill), 1, org_type, high))
        con.commit()


def reset():
    with closing(db.connect()) as con:
        for table in ("matches", "rule_log", "profiles"):
            con.execute(f"DELETE FROM {table}")
        con.execute("DELETE FROM sqlite_sequence")
        con.commit()
    seed()


def ensure_seeded():
    if not db.one("SELECT id FROM profiles LIMIT 1"):
        seed()
