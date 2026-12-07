# Human-AI Collaboration Statement

> Template. Every `TODO (team to fill in)` must be completed truthfully before submission. Do not leave invented claims.

## 1. Team members and roles
TODO (team to fill in): names, roles, who presents.

## 2. Parts written by humans
TODO (team to fill in): list files, features or decisions the team wrote or made by hand.

## 3. Parts written or suggested by AI tools
TODO (team to fill in): name every AI tool used (including any coding assistant), what it produced, and which files.

## 4. How the team reviewed and tested AI-written code
TODO (team to fill in): who read which files, what was changed, how tests (`pytest`) and the live demo were checked.

## 5. The AI's role inside the product (true by design)
- Optionally reads a short message into a draft profile (role, skill, level, languages, slots).
- Optionally words the "why this match" note and a draft intro message that the app never sends.
- It receives only the skill text after phone numbers, emails and long digit strings are removed, capped at 300 characters. It never receives names, areas or other profile fields.
- All AI output is validated. If it fails, the app falls back to a keyword parser and template text, and says so in the header badge.
- It never decides safety rules, scores, ranking or routing.

## 6. The human's role inside the product (true by design)
Users describe their need, check and correct the profile, and both sides must confirm a match. Meetings are in public places or at Repair Cafés.

## 7. Ethical safeguards (true by design)
No phone, email or address fields · everyone shown as unverified · high-risk jobs routed to partner organisations only · off-topic requests refused · demo data labelled simulated · impact figures labelled as estimates from illustrative assumptions.

## 8. What the team learned
TODO (team to fill in).
