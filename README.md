# HunarSetu (हुनरसेतु)

*Skills are the cheapest way to stop things becoming waste.* HunarSetu connects people who can fix, mend or grow
with people who need something fixed or want to learn. Built for Cognisphere, Diverse Quantum 2026 (theme: AI for a sustainable tomorrow).

## What it does
1. You type a need or an offer in Hindi, English or Hinglish (Roman or Devanagari).
2. The text becomes a profile (AI if available, keyword parser otherwise). You check and correct it.
3. Our code finds and ranks matches, applies safety rules, and explains each match in plain words.
4. Both people must confirm. No phone numbers, emails or addresses exist anywhere in the app.
5. An impact page shows swaps and an **estimate** of waste kept out.

**SDG link:** only about 30 waste-cutting skills exist (repair, mending, composting, reuse). The result supports SDG 12
(responsible consumption); the method, partnerships between individuals, Repair Cafés, schools and NGOs, supports SDG 17.

## Run it
Dev (Windows): `run_dev.bat`. Or: `pip install -r requirements.txt` then `python app.py`. It opens your browser on a free local port (127.0.0.1 only).

Tests: `pytest`

### Build the Windows executable
Run `build_exe.bat`. It creates `dist\HunarSetu\HunarSetu.exe` (onedir, preferred: faster start, fewer antivirus alerts)
and `dist\HunarSetu-onefile.exe`. GitHub Actions also builds the onedir exe on every push (Actions tab, artifact `HunarSetu-windows`).

Unsigned executables can trigger Windows SmartScreen. Click **More info**, then **Run anyway**.

### Optional: free AI key (Gemini or OpenRouter)
The app works fully without one. To enable AI wording, copy `config.example.json` to `config.json` next to the app and fill
**one** key, or set it as an environment variable (this is how to do it on a host such as Render):

| Provider | Key | Environment variable |
| --- | --- | --- |
| Google Gemini (free tier) | `gemini_api_key` | `GEMINI_API_KEY` |
| OpenRouter (use a model whose id ends in `:free`) | `openrouter_api_key` | `OPENROUTER_API_KEY` |

Set `provider` (or `AI_PROVIDER`) to `gemini` or `openrouter`; if you leave it out, whichever key exists is used.
Set the model in `model` (or `AI_MODEL`). Free model names change often, so check the provider's current list.
`config.json` is git-ignored. Never commit a key or paste it into chat. Free tiers have rate limits; the app falls back to keywords automatically.

### Rename the zones
`data/localities.json` holds placeholder zones (Zone A to F on a grid). **Rename them to real local area names before the demo.**

## Architecture
- `app.py` Flask routes and startup (waitress, 127.0.0.1) · `db.py` SQLite · `catalog.py` skills, zones, slots
- `keyword_parser.py` offline parser · `ai.py` Gemini call, scrubbing, validation, cache, fallback
- `rules.py` safety rules R1 to R5 · `matching.py` scoring · `explain.py` why-text and intro draft · `impact.py` estimates · `seed.py` simulated data
- `static/` one page, vanilla JavaScript, no external assets. Everything runs offline.

## Who does what
- **Human:** describes the need, checks the profile, confirms a match, meets safely.
- **AI (optional):** reads the text into a draft profile; words the "why" note and an intro draft. Sees only scrubbed skill text (no names, areas, phone numbers or emails).
- **Our code:** safety rules, scoring and ranking, two-sided confirmation, impact maths. AI output is validated and can never change a rule, score or route.
- **Fallback:** keyword parser and template sentences. The header badge shows "AI on", "AI unavailable, using keywords" or "Offline mode".

Score = 0.5 × skill fit + 0.3 × time overlap + 0.2 × area closeness (weights in `config.py`). Matches under 0.4 are marked weak.

## Safety rules
R1 high-risk need goes to partner organisations only · R2 gas/mains/battery-hazard words raise risk to high whatever the AI chose ·
R3 medium risk means public meetings only · R4 individuals cannot offer high-risk repairs · R5 non-sustainability requests are refused.
Fired rules are stored in `rule_log` and shown in the UI under "Why am I seeing this?".

## Ethics and safeguards
No contact details collected or shared · everyone shown as unverified · high-risk jobs never go to neighbours ·
off-topic requests refused · estimates and demo data are always labelled.

## How impact is estimated
Each confirmed swap adds `kg_per_swap` for its skill group from `data/impact_assumptions.json`. These values are
**illustrative assumptions, not measured data**; the dashboard says so wherever a number appears.
A swap is counted once, only when both sides confirm.

| Group | kg per swap |
| --- | --- |
| small electronics | 0.3 |
| mains appliance | 2.0 |
| textiles | 0.4 |
| bicycle | 10.0 |
| furniture | 5.0 |
| composting | 3.0 |
| plumbing | 1.0 |
| small goods | 0.5 |
| gardening | 1.0 |
| food | 0.8 |
| water | 0.5 |
| energy | 0.5 |

## Known limitations
No real users yet · profiles are not verified · all demo people and partner organisations are simulated and invented ·
Gemini free tier has rate limits (the app falls back automatically) · the Gemini and OpenRouter request formats were written from
memory and have not been tested with a real key · impact numbers are estimates · the data has 32 skills, a few more than the "about 30" in the brief.

## Future work
Verification through Repair Cafés and schools · a real map instead of grid zones · a mobile app.
