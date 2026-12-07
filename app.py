"""Flask routes, startup, and browser launch."""
import os
import re
import socket
import threading
import webbrowser
from concurrent.futures import ThreadPoolExecutor

from flask import Flask, jsonify, request, send_from_directory
from waitress import serve
from werkzeug.exceptions import BadRequest, HTTPException, NotFound

import ai
import catalog
import config
import db
import explain
import impact
import matching
import rules
import seed

app = Flask(__name__, static_folder=None)
STATIC_DIR = config.resource_path("static")


# ---------- pages ----------
@app.get("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/static/<path:name>")
def static_files(name):
    return send_from_directory(STATIC_DIR, name)


# ---------- errors: always JSON, never a stack trace ----------
@app.errorhandler(HTTPException)
def http_error(e):
    return jsonify(error=e.description), e.code


@app.errorhandler(Exception)
def server_error(e):
    app.logger.exception("Unhandled error")
    return jsonify(error="Something went wrong on our side. Please try again."), 500


# ---------- helpers ----------
def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BadRequest("Send a JSON object.")
    return data


def choice(data, key, allowed):
    value = data.get(key)
    if value not in allowed:
        raise BadRequest(f"'{key}' must be one of: {', '.join(allowed)}.")
    return value


def subset(data, key, allowed, required=False):
    value = data.get(key, [])
    if not isinstance(value, list) or not set(value) <= set(allowed) or (required and not value):
        raise BadRequest(f"'{key}' must be a list of: {', '.join(allowed)}.")
    return [v for v in allowed if v in value]


def clean_profile(data):
    name = data.get("first_name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 30 or re.search(r"[\d@<>]", name):
        raise BadRequest("Please enter a first name only (up to 30 letters, no digits or @).")
    text = data.get("raw_text", "")
    if not isinstance(text, str) or len(text) > config.MAX_TEXT:
        raise BadRequest(f"Text must be at most {config.MAX_TEXT} characters.")
    skill = data.get("skill_id")
    return {"first_name": name.strip(),
            "locality_id": choice(data, "locality_id", catalog.LOCALITIES),
            "role": choice(data, "role", catalog.ROLES),
            "skill_id": skill if isinstance(skill, str) else None,
            "level": choice(data, "level", catalog.LEVELS),
            "languages": subset(data, "languages", catalog.LANGUAGES, required=True),
            "slots": subset(data, "slots", catalog.SLOTS),
            "raw_text": ai.scrub(text),
            "parsed_by": choice(data, "parsed_by", ("ai", "keyword", "manual")),
            "is_org": 0}


def log_rules(profile_id, result):
    for r in result["fired"]:
        db.execute("INSERT INTO rule_log (profile_id, rule_id, message) VALUES (?,?,?)",
                   (profile_id, r["id"], r["message"]))


def person(p):
    s = catalog.SKILLS[p["skill_id"]]
    return {"id": p["id"], "first_name": p["first_name"], "role": p["role"], "skill_id": s["id"],
            "skill_label": s["label_en"], "skill_label_hi": s["label_hi"], "level": p["level"],
            "locality": catalog.LOCALITIES[p["locality_id"]]["label"], "risk": p["risk"],
            "is_org": bool(p["is_org"]), "org_type": p["org_type"], "simulated": bool(p["is_simulated"])}


def guidance(need, offer, outcome):
    lines = ["Meet in a public place or at a Repair Café, in daytime.", "Tell a friend or family member where you are going.",
             "HunarSetu shares no phone numbers or addresses. Agree any contact details yourselves, in person."]
    if outcome == "PUBLIC_ONLY" or "medium" in (need["risk"], offer["risk"]):
        lines.insert(1, "This repair carries some risk: never meet at home.")
    return lines


# ---------- API ----------
@app.get("/api/config")
def api_config():
    return jsonify(catalog.public_config())


@app.get("/api/health")
def api_health():
    return jsonify(ai.health())


@app.post("/api/mode")
def api_mode():
    flag = body().get("offline")
    if not isinstance(flag, bool):
        raise BadRequest("'offline' must be true or false.")
    ai.set_offline(flag)
    return jsonify(ai.health())


@app.post("/api/parse")
def api_parse():
    text = body().get("text")
    if not isinstance(text, str) or not text.strip():
        raise BadRequest("Please type what you need or what you can teach.")
    if len(text) > config.MAX_TEXT:
        raise BadRequest(f"Please keep it under {config.MAX_TEXT} characters.")
    return jsonify(ai.parse_profile(text))


@app.post("/api/profiles")
def api_save_profile():
    p = clean_profile(body())
    result = rules.evaluate(p, p["raw_text"])
    if result["outcome"] == "REFUSE":
        log_rules(None, result)
        return jsonify(saved=False, outcome="REFUSE", risk=None, rules=result["fired"])
    pid = db.execute(
        "INSERT INTO profiles (first_name, locality_id, role, skill_id, level, languages, slots, raw_text, "
        "parsed_by, risk, is_org, is_simulated) VALUES (?,?,?,?,?,?,?,?,?,?,0,0)",
        (p["first_name"], p["locality_id"], p["role"], p["skill_id"], p["level"], ",".join(p["languages"]),
         ",".join(p["slots"]), p["raw_text"], p["parsed_by"], result["risk"]))
    log_rules(pid, result)
    return jsonify(saved=True, profile_id=pid, outcome=result["outcome"], risk=result["risk"], rules=result["fired"])


def _fill_text(need, offer, match_id, parts):
    why, intro = explain.why_and_intro(need, offer, parts)
    db.execute("UPDATE matches SET why_text=?, intro_text=? WHERE id=?", (why, intro, match_id))


@app.get("/api/profiles/<int:pid>/matches")
def api_matches(pid):
    prof = db.one("SELECT * FROM profiles WHERE id=?", (pid,))
    if not prof:
        raise NotFound("Profile not found.")
    result = rules.evaluate(prof, prof["raw_text"])
    out = {"outcome": result["outcome"], "risk": result["risk"], "rules": result["fired"], "matches": []}
    if result["outcome"] in ("REFUSE", "EXCLUDED"):
        return jsonify(out)
    pairs = (matching.find_matches(prof, result["outcome"]) if prof["role"] == "need"
             else matching.reverse_view(prof))
    rows = []
    for other, card in pairs:
        need, offer = (prof, other) if prof["role"] == "need" else (other, prof)
        mid = matching.ensure_match(need["id"], offer["id"], card)
        rows.append((mid, need, offer, other, card))
    todo = [r for r in rows if not db.one("SELECT why_text FROM matches WHERE id=?", (r[0],))["why_text"]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda r: _fill_text(r[1], r[2], r[0], r[4]["parts"]), todo))
    for mid, need, offer, other, card in rows:
        m = db.one("SELECT status, why_text, intro_text FROM matches WHERE id=?", (mid,))
        out["matches"].append({"match_id": mid, "status": m["status"], "person": person(other), **card,
                               "why": m["why_text"], "intro": m["intro_text"],
                               "guidance": guidance(need, offer, result["outcome"])})
    return jsonify(out)


def _match_or_404(mid):
    m = db.one("SELECT * FROM matches WHERE id=?", (mid,))
    if not m:
        raise NotFound("Match not found.")
    return m


@app.post("/api/matches/<int:mid>/accept")
def api_accept(mid):
    side = choice(body(), "side", ("need", "offer"))
    m = _match_or_404(mid)
    if m["status"] == "declined":
        return jsonify(error="This match was declined."), 409
    seen = {"need_accepted": {"need"}, "offer_accepted": {"offer"}, "confirmed": {"need", "offer"}}
    sides = seen.get(m["status"], set()) | {side}
    status = "confirmed" if sides == {"need", "offer"} else f"{side}_accepted"
    if status == "confirmed" and m["status"] != "confirmed":
        db.execute("UPDATE matches SET status='confirmed', confirmed_at=CURRENT_TIMESTAMP WHERE id=?", (mid,))
    elif status != "confirmed":
        db.execute("UPDATE matches SET status=? WHERE id=?", (status, mid))
    return jsonify(match_id=mid, status=status)


@app.post("/api/matches/<int:mid>/decline")
def api_decline(mid):
    m = _match_or_404(mid)
    if m["status"] == "confirmed":
        return jsonify(error="A confirmed swap cannot be declined."), 409
    db.execute("UPDATE matches SET status='declined' WHERE id=?", (mid,))
    return jsonify(match_id=mid, status="declined")


@app.get("/api/impact")
def api_impact():
    return jsonify(impact.summary())


@app.post("/api/demo/reset")
def api_reset():
    seed.reset()
    return jsonify(ok=True)


# ---------- startup ----------
def setup():
    db.init()
    seed.ensure_seeded()


def free_port():
    with socket.socket() as s:
        s.bind((config.HOST, 0))
        return s.getsockname()[1]


def main():
    setup()
    hosted_port = os.environ.get("PORT")  # set only by an online host; the Windows exe never has it
    if hosted_port:
        serve(app, host="0.0.0.0", port=int(hosted_port), threads=4)
        return
    port = free_port()
    url = f"http://{config.HOST}:{port}/"
    print(f"HunarSetu is running at {url}", flush=True)
    print("Close this window to stop the app.", flush=True)
    threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    serve(app, host=config.HOST, port=port, threads=4)


if __name__ == "__main__":
    main()
