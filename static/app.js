"use strict";
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

/* Build DOM with text nodes only, so user text can never become markup. */
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid);
  return el;
}

async function api(path, body) {
  const opts = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let res;
  try { res = await fetch(path.replace(/^\//, ""), opts); } catch { throw new Error("Cannot reach the app. Is it still running?"); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data;
}

const EXAMPLES = [
  ["Mixer grinder kharab", "Mera mixer grinder kharab ho gaya hai, weekend subah koi theek kar sakta hai?"],
  ["Silai sikha sakti hoon", "Main silai aur kapdon ki mending sikha sakti hoon, weekend subah free hoon"],
  ["Gas stove problem", "Gas stove se gas leak ho rahi hai aur cylinder ka regulator bhi kharab hai"],
  ["Composting seekhna", "Ghar ke kitchen waste se khad banana seekhna hai, shaam ko time hai"],
  ["Off-topic example", "Mujhe movie ticket chahiye"],
];
const REASONS = {
  no_key: "No AI key is set.", offline_mode: "Offline mode is on.", timeout: "The AI took too long.",
  http_error: "The AI could not be reached.", bad_json: "The AI reply failed our checks.",
  invalid_skill: "The AI reply failed our checks.",
};
const ROLE_TEXT = { need: "needing help", offer: "offering a skill" };
const STATUS_TEXT = {
  suggested: "", need_accepted: "The needing person has accepted. Now switch “Act as” to the offering person and accept.",
  offer_accepted: "The offering person has accepted. Now switch “Act as” to the needing person and accept.",
  declined: "Declined.",
};

let cfg, draft = null, saved = null;

/* ---------- routing, steps, reveal ---------- */
function route() {
  const name = ["find", "impact", "how"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "find";
  $$("[data-view]").forEach((v) => { v.hidden = v.id !== name; });
  $$("[data-route]").forEach((a) => (a.dataset.route === name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  if (name === "impact") loadImpact();
  if (name === "how") $$(".col, .panel.flat").forEach((el) => watch(el, "reveal"));
}
const io = new IntersectionObserver((entries) => entries.forEach((e) => {
  if (e.isIntersecting) { e.target.classList.add(e.target.classList.contains("match") ? "go" : "in"); io.unobserve(e.target); }
}), { threshold: 0.15 });
function watch(el, cls) { if (cls) el.classList.add(cls); io.observe(el); }

function setStep(n) {
  $$(".steps li").forEach((li) => li.classList.toggle("on", Number(li.dataset.step) <= n));
  $("#bridge").setAttribute("class", `bridge s${n}`);
}
function show(el) { el.hidden = false; el.classList.remove("enter"); void el.offsetWidth; el.classList.add("enter"); }

/* ---------- header status ---------- */
async function refreshHealth() {
  const hl = await api("/api/health");
  const b = $("#ai-badge");
  const ok = hl.ai_configured && ["ok", "untested"].includes(hl.ai_last_status);
  b.textContent = hl.offline_mode ? "Offline mode" : ok ? "AI on" : "AI unavailable, using keywords";
  b.classList.toggle("warn", hl.offline_mode || !ok);
  b.title = hl.ai_configured ? `AI status: ${hl.ai_last_status} ${hl.ai_detail || ""}`.trim() : "No Gemini key in config.json. The keyword parser is used.";
  $("#offline").checked = hl.offline_mode;
}

/* ---------- step 1: describe ---------- */
async function onDescribe(e) {
  e.preventDefault();
  const text = $("#text").value.trim(), err = $("#describe-error"), btn = $("#describe-btn");
  err.textContent = "";
  if (!text) { err.textContent = "Please type what you need or what you can teach."; $("#text").focus(); return; }
  btn.disabled = true; btn.textContent = "Understanding…";
  try {
    draft = await api("/api/parse", { text });
    fillProfile(draft, text);
    refreshHealth().catch(() => {});
  } catch (ex) { err.textContent = ex.message; }
  btn.disabled = false; btn.textContent = "Understand my request";
}

/* ---------- step 2: check profile ---------- */
function skillOptions() {
  const sel = $("#skill");
  sel.replaceChildren(h("option", { value: "" }, "Choose a skill…"));
  const cats = [...new Set(cfg.skills.map((s) => s.category))];
  for (const c of cats) {
    sel.append(h("optgroup", { label: c }, cfg.skills.filter((s) => s.category === c)
      .map((s) => h("option", { value: s.id }, `${s.label_en} (${s.label_hi})`))));
  }
}
function fillProfile(d, rawText) {
  $$("input[name=role]").forEach((r) => { r.checked = r.value === d.role; });
  $("#skill").value = d.skill_id || "";
  $("#level").value = d.level;
  $$("input[name=languages]").forEach((c) => { c.checked = d.languages.includes(c.value); });
  $$("#slots-field input").forEach((c) => { c.checked = d.slots.includes(c.value); });
  const label = (id) => cfg.skills.find((s) => s.id === id).label_en;
  const note = $("#parse-note");
  note.replaceChildren(...[
    h("span", { class: `tag ${d.source === "ai" ? "" : "kw"}` }, d.source === "ai" ? "Read by AI" : "Read by keywords"),
    d.reason ? h("span", { class: "hint" }, `${REASONS[d.reason] || ""} ${d.detail || ""}`.trim()) : null,
    !d.skill_id ? h("span", {}, d.suggestions.length
      ? `We were not sure of the skill. Could it be: ${d.suggestions.map(label).join(", ")}?`
      : "We could not find a sustainability skill in your message. Pick one from the list, or press Save to see why.") : null,
    !d.role ? h("span", {}, "Please tell us if you want help or can offer it.") : null].filter(Boolean));
  $("#check").dataset.raw = rawText;
  $("#profile-error").textContent = "";
  $("#results").hidden = true;
  show($("#check"));
  setStep(2);
  $("#check").scrollIntoView({ behavior: "smooth", block: "start" });
  ($("input[name=role]:checked") ? $("#first_name") : $("input[name=role]")).focus({ preventScroll: true });
}

async function onSave(e) {
  e.preventDefault();
  const err = $("#profile-error"), btn = $("#save-btn");
  const role = ($("input[name=role]:checked") || {}).value;
  const skill = $("#skill").value;
  const langs = $$("input[name=languages]:checked").map((c) => c.value);
  let name = $("#first_name").value.trim();
  err.textContent = "";
  if (skill) {  // a blank skill goes to the server unchanged so rule R5 can explain the refusal
    if (!role) { err.textContent = "Please choose: get help, or offer or teach."; $("input[name=role]").focus(); return; }
    if (!name) { err.textContent = "Please enter your first name."; $("#first_name").focus(); return; }
    if (!langs.length) { err.textContent = "Please choose at least one language."; return; }
  }
  btn.disabled = true; btn.textContent = "Saving…";
  try {
    const res = await api("/api/profiles", {
      first_name: name || "Guest", locality_id: $("#locality").value, role: role || "need", skill_id: skill || null,
      level: $("#level").value, languages: langs.length ? langs : ["en"],
      slots: $$("#slots-field input:checked").map((c) => c.value), raw_text: $("#check").dataset.raw || "",
      parsed_by: draft && draft.skill_id === skill && draft.role === role ? draft.source : "manual",
    });
    saved = { role, skill, name };
    if (res.saved) renderMatches(await api(`/api/profiles/${res.profile_id}/matches`));
    else renderMatches({ outcome: "REFUSE", rules: res.rules, matches: [] });
  } catch (ex) { err.textContent = ex.message; }
  btn.disabled = false; btn.textContent = "Save and find matches";
}

/* ---------- step 3: results ---------- */
function renderMatches(data) {
  const body = $("#results-body");
  body.replaceChildren();
  const skillLabel = saved.skill ? cfg.skills.find((s) => s.id === saved.skill).label_en : "";
  const banners = {
    REFUSE: ["banner safety", "We cannot help with this one"],
    ROUTE_PARTNER: ["banner safety", "Safety route: this job goes to professionals"],
    EXCLUDED: ["banner public", "Saved, but not listed"],
    PUBLIC_ONLY: ["banner public", "Meet in a public place"],
  };
  if (banners[data.outcome]) {
    const [cls, title] = banners[data.outcome];
    body.append(h("div", { class: cls }, h("p", {}, h("strong", {}, title)), data.rules.map((r) => h("p", {}, r.message))));
  }
  if (data.rules.length) {
    body.append(h("details", { class: "why-rules", open: true }, h("summary", {}, "Why am I seeing this?"),
      h("ul", {}, data.rules.map((r) => h("li", {}, h("span", { class: "rid" }, r.id), h("strong", {}, r.title), ": ", r.message)))));
  }
  const heading = $("#results-h");
  if (data.outcome === "REFUSE") heading.textContent = "Not a sustainability skill";
  else if (data.outcome === "EXCLUDED") heading.textContent = "Your offer is saved";
  else if (data.outcome === "ROUTE_PARTNER") heading.textContent = "Partner organisations";
  else heading.textContent = saved.role === "offer" ? "People who could use your skill" : "Your matches";
  if (data.outcome !== "REFUSE" && data.outcome !== "EXCLUDED") {
    body.append(h("p", { class: "hint" }, `${saved.name}, ${ROLE_TEXT[saved.role]}: ${skillLabel}. Ranked by our code, not by AI.`));
    if (!data.matches.length) {
      body.append(h("div", { class: "empty" }, h("p", {}, h("strong", {}, "No match yet.")),
        h("p", {}, saved.role === "need" ? "Nobody nearby offers this skill right now. Your request is saved, so someone who offers it can find you."
          : "Nobody has asked for this skill yet. Your offer is saved.")));
    } else {
      body.append(h("div", { class: "matches" }, data.matches.map(matchCard)));
    }
  }
  $("#results").hidden = true; show($("#results"));
  setStep(3);
  $$(".match", body).forEach((m) => watch(m));
  heading.focus({ preventScroll: true });
  $("#results").scrollIntoView({ behavior: "smooth", block: "start" });
}

function bar(cls, label, v) {
  const fill = h("i");
  fill.style.setProperty("--v", v);
  return h("div", { class: `bar ${cls}` }, h("span", {}, label), h("div", { class: "track" }, fill), h("b", {}, `${Math.round(v * 100)}%`));
}

function matchCard(m) {
  const p = m.person, name = `act-${m.match_id}`;
  const state = h("p", { class: "state", "aria-live": "polite" }, STATUS_TEXT[m.status] || "");
  const actions = h("div", { class: "actions" });
  const card = h("article", { class: `match risk-${p.risk}${m.status === "declined" ? " declined" : ""}` });

  const send = async (kind, side) => {
    try {
      const r = await api(`/api/matches/${m.match_id}/${kind}`, kind === "accept" ? { side } : {});
      m.status = r.status;
      card.classList.toggle("declined", r.status === "declined");
      state.textContent = STATUS_TEXT[r.status] || "";
      if (r.status === "confirmed") {
        card.classList.add("confirmed");
        actions.replaceWith(h("div", { class: "confirmed-box", role: "status" }, h("h4", {}, "Swap confirmed"),
          h("ul", {}, m.guidance.map((g) => h("li", {}, g)))));
      }
    } catch (ex) { state.textContent = ex.message; }
  };
  const ownSide = saved.role;
  actions.append(
    h("fieldset", {}, h("legend", {}, "Act as:"),
      h("label", {}, h("input", { type: "radio", name, value: "need", checked: ownSide === "need" }), "needing person"),
      h("label", {}, h("input", { type: "radio", name, value: "offer", checked: ownSide === "offer" }), "offering person")),
    h("button", { class: "btn small", type: "button", onclick: () => send("accept", $(`input[name=${name}]:checked`, card).value) }, "Accept"),
    h("button", { class: "btn small ghost", type: "button", onclick: () => send("decline") }, "Decline"), state);

  card.append(
    h("div", { class: "meta-head" }, h("h3", {}, p.first_name)),
    h("div", { class: "meta" },
      h("span", { class: "tag plain" }, p.skill_label), h("span", { class: "tag plain" }, p.locality),
      h("span", { class: "tag plain" }, "unverified"),
      p.is_org ? h("span", { class: "tag" }, "partner (simulated)") : p.simulated ? h("span", { class: "tag plain" }, "simulated") : null,
      h("span", { class: `tag risk-${p.risk}` }, `risk: ${p.risk}`),
      m.weak ? h("span", { class: "tag kw" }, "weak match") : null),
    h("div", { class: "bars", role: "group", "aria-label": "Score breakdown" },
      bar("skill", "Skill", m.parts.skill), bar("time", "Time", m.parts.time), bar("area", "Area", m.parts.area),
      h("span", { class: "total" }, `Score ${m.parts.score.toFixed(2)}`)),
    m.shared_languages.length ? h("p", { class: "hint" }, `You both speak: ${m.shared_languages.map((l) => (l === "hi" ? "Hindi" : "English")).join(", ")}.`) : null,
    h("p", { class: "why" }, m.why),
    h("details", {}, h("summary", {}, "Draft: you review before using"),
      h("p", { class: "draft" }, m.intro), h("p", { class: "hint" }, "HunarSetu never sends this. Copy it only if you want to use it.")),
    m.status === "confirmed" ? null : actions);
  if (m.status === "confirmed") {
    card.classList.add("confirmed");
    card.append(h("div", { class: "confirmed-box" }, h("h4", {}, "Swap confirmed"), h("ul", {}, m.guidance.map((g) => h("li", {}, g)))));
  }
  return card;
}

/* ---------- impact ---------- */
async function loadImpact() {
  const body = $("#impact-body");
  try {
    const d = await api("/api/impact");
    const tile = (n, l) => h("div", { class: "tile" }, h("div", { class: "n" }, n), h("div", { class: "l" }, l));
    body.replaceChildren(
      h("div", { class: "tiles" }, tile(String(d.swaps), "swaps confirmed"), tile(String(d.people_trained), "people helped or trained"),
        tile(`${d.kg_estimate} kg`, "estimated waste kept out (estimate)")),
      d.swaps ? h("table", {}, h("caption", { class: "hint" }, "Estimated, by category"),
        h("thead", {}, h("tr", {}, h("th", {}, "Category"), h("th", { class: "num" }, "Swaps"), h("th", { class: "num" }, "Est. kg"))),
        h("tbody", {}, d.by_category.map((c) => h("tr", {}, h("td", {}, c.category), h("td", { class: "num" }, String(c.swaps)), h("td", { class: "num" }, String(c.kg))))))
        : h("div", { class: "empty" }, h("p", {}, "No confirmed swaps yet. Find a match and confirm it as both people to see it counted here.")),
      h("details", { class: "why-rules" }, h("summary", {}, "Assumptions behind the estimate"),
        h("p", { class: "hint" }, `Status: ${d.status}.`),
        h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Group"), h("th", { class: "num" }, "kg per swap"), h("th", {}, "Note"))),
          h("tbody", {}, d.assumptions.map((a) => h("tr", {}, h("td", {}, a.group.replace(/_/g, " ")), h("td", { class: "num" }, String(a.kg_per_swap)), h("td", {}, a.note)))))));
    $$(".tile", body).forEach((t) => watch(t, "reveal"));
  } catch (ex) { body.replaceChildren(h("p", { role: "alert" }, ex.message)); }
}

/* ---------- init ---------- */
function restart() {
  $("#check").hidden = true; $("#results").hidden = true; $("#text").value = "";
  setStep(1); window.scrollTo({ top: 0, behavior: "smooth" }); $("#text").focus({ preventScroll: true });
}

async function init() {
  setStep(1);
  const chips = $(".chips");
  EXAMPLES.forEach(([label, text]) => chips.append(h("button", {
    class: "chip", type: "button", onclick: () => { $("#text").value = text; $("#describe").requestSubmit(); },
  }, label)));
  $("#describe").addEventListener("submit", onDescribe);
  $("#profile-form").addEventListener("submit", onSave);
  $("#restart").addEventListener("click", restart);
  $("#offline").addEventListener("change", async (e) => {
    try { await api("/api/mode", { offline: e.target.checked }); } finally { refreshHealth().catch(() => {}); }
  });
  $("#reset").addEventListener("click", async () => {
    if (!confirm("This deletes every profile and match, including ones you saved, and reloads the demo data. Continue?")) return;
    await api("/api/demo/reset", {}); loadImpact();
  });
  addEventListener("hashchange", route);
  try {
    cfg = await api("/api/config");
    skillOptions();
    $("#locality").replaceChildren(...cfg.localities.map((z) => h("option", { value: z.id }, z.label)));
    $("#slots-field").append(...cfg.slots.map((s) => h("label", {}, h("input", { type: "checkbox", name: "slots", value: s.id }), h("span", {}, s.label))));
    await refreshHealth();
  } catch (ex) { $("#describe-error").textContent = ex.message; }
  route();
}
init();
