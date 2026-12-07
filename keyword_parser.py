"""Offline text -> profile draft. Same shape as the AI parser, with source 'keyword'."""
import re

import catalog

_PUNCT = re.compile(r"[!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~।॥]")
_VARIANTS = {"subha": "subah", "sham": "shaam", "khaad": "khad", "kapre": "kapde",
             "chahie": "chahiye", "chaahiye": "chahiye", "seekhni": "seekhna", "sikhna": "seekhna"}

NEED_WORDS = ["chahiye", "kharab", "nahi chalta", "nahi chal", "seekhna", "learn", "broken", "need",
              "help", "kaise", "theek karwana", "चाहिए", "खराब", "सीखना", "सीखनी", "मदद", "कैसे"]
OFFER_WORDS = ["sikha sakta", "sikha sakti", "sikha sakte", "kar sakta", "kar sakti", "kar sakte",
               "can teach", "can fix", "can repair", "offer", "free hoon", "free hu",
               "सिखा सकता", "सिखा सकती", "कर सकता", "कर सकती", "सिखा सकते"]

DAY_WORDS = {
    "we": ["weekend", "saturday", "sunday", "shanivar", "ravivar", "वीकेंड", "शनिवार", "रविवार"],
    "wd": ["weekday", "weekdays", "monday", "friday", "somvar", "सोमवार"],
}
TIME_WORDS = {
    "morning": ["morning", "subah", "सुबह"],
    "afternoon": ["afternoon", "dopahar", "दोपहर"],
    "evening": ["evening", "shaam", "शाम"],
}
LEVEL_WORDS = {
    "expert": ["expert", "years", "saalon", "एक्सपर्ट"],
    "intermediate": ["intermediate"],
    "beginner": ["beginner", "naya", "seekh raha", "शुरुआत"],
}
MIN_SCORE = 3


def normalize(text):
    t = _PUNCT.sub(" ", text.lower())
    t = " ".join(t.split())
    return " ".join(_VARIANTS.get(w, w) for w in t.split(" "))


def _hit(phrase, text):
    """Latin phrases match on word boundaries; Devanagari matches as a substring (suffixes attach)."""
    if re.search(r"[ऀ-ॿ]", phrase):
        return phrase in text
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text) is not None


def _count(words, text):
    return sum(1 for w in words if _hit(w, text))


def score_skills(text):
    """[(score, skill_id)] best first. Longer alias matches count more."""
    scored = []
    for sid, s in catalog.SKILLS.items():
        aliases = {normalize(a) for a in s["aliases"]}
        score = sum(len(a.replace(" ", "")) for a in aliases if _hit(a, text))
        if score:
            scored.append((score, sid))
    return sorted(scored, reverse=True)


def _slots(text):
    days = [d for d, words in DAY_WORDS.items() if _count(words, text)] or ["wd", "we"]
    times = [t for t, words in TIME_WORDS.items() if _count(words, text)]
    mentioned_day = any(_count(w, text) for w in DAY_WORDS.values())
    if not times and not mentioned_day:
        return []
    out = [s for s in catalog.SLOTS
           if s.split("_")[0] in days and (not times or s.split("_")[1] in times)]
    return out


def parse(text, reason=None):
    t = normalize(text)
    scored = score_skills(t)
    suggestions = [sid for _, sid in scored[:3]]
    skill_id = None
    if scored and scored[0][0] >= MIN_SCORE and (len(scored) == 1 or scored[0][0] > scored[1][0]):
        skill_id = scored[0][1]

    need, offer = _count(NEED_WORDS, t), _count(OFFER_WORDS, t)
    role = "need" if need > offer else "offer" if offer > need else None

    level = next((lv for lv, w in LEVEL_WORDS.items() if _count(w, t)), None)
    level = level or ("intermediate" if role == "offer" else "beginner")

    langs = []
    if re.search(r"[ऀ-ॿ]", text) or _count(NEED_WORDS + OFFER_WORDS, t) or "hai" in t.split():
        langs.append("hi")
    if re.search(r"[A-Za-z]", text):
        langs.append("en")

    return {"role": role, "skill_id": skill_id, "level": level, "languages": langs or ["en"],
            "slots": _slots(t), "confidence": round(min(1.0, scored[0][0] / 12), 2) if scored else 0.0,
            "source": "keyword", "reason": reason, "suggestions": suggestions}
