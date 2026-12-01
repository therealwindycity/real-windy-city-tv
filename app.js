/* Source-backed civic archive. Shared search and integrity rules also run in the public MCP. */
import { attribution, eventInfo, rankEvents, speakerRollCall, withoutDossiers, EVENT_METHOD, VOTE_METHOD } from "./lib/records.js";
import { rankRecords, searchCollections, SEARCH_METHOD, tokenize } from "./lib/search.js";

const BASE = window.RWC_BASE || "./";
const DB = { city: null, episodes: [], turns: [], speakers: [], ordinances: [], docs: null, seasons: new Map(), provenance: null };
const state = new Map();
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n) => Number(n || 0).toLocaleString("en-US");
const href = (url) => {
  try { const u = new URL(url, location.href); return url && ["https:", "http:"].includes(u.protocol) ? esc(u.href) : ""; } catch { return ""; }
};
const external = (url, label) => href(url) ? `<a class="btn btn-sky" href="${href(url)}" target="_blank" rel="noopener noreferrer">${esc(label)} ↗</a>` : "";
const routeLink = (hash, label) => `<a class="btn" href="#${esc(hash)}">${esc(label)}</a>`;
const root = document.getElementById("appRoot");
let renderVersion = 0;
async function json(path) {
  const r = await fetch(BASE + path);
  if (!r.ok) throw new Error(`Could not load ${path} (HTTP ${r.status})`);
  return withoutDossiers(await r.json());
}
async function docs() { return DB.docs ||= await json("data/documents_compact.json"); }
async function season(year) {
  if (!DB.seasons.has(year)) {
    const pending = json(`data/seasons/${year}.json`).catch((e) => { DB.seasons.delete(year); throw e; });
    DB.seasons.set(year, pending);
  }
  return DB.seasons.get(year);
}
async function rollCall(speaker) {
  const years = [...new Set(DB.episodes.map((e) => e.season))], seasons = new Map(), failed = [];
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(4, years.length) }, async () => {
    while (next < years.length) {
      const year = years[next++];
      try { seasons.set(year, await season(year)); } catch { failed.push(year); }
    }
  }));
  return speakerRollCall(speaker, DB.speakers, DB.episodes, seasons, failed.sort());
}
function badge(t) {
  const a = attribution(t);
  return `<span class="tag ${a.speakerConfirmed ? "tag-emerald" : "tag-amber"}" data-verification="${a.speakerVerification}" title="${esc(a.speakerVerificationNote)}">${a.speakerConfirmed ? "✓ Verified speaker" : "⚠ Unverified speaker"}</span>`;
}
function clipUrl(t) {
  if (t.videoTiming === "removed") return "";
  return t.brandedMp4Url || t.directMp4Url || (t.sourceMeetingMp4Url ? `${t.sourceMeetingMp4Url}#t=${t.startSec || 0},${t.endSec || (t.startSec || 0) + (t.durationSec || 0)}` : "") || (t.youtubeId ? `https://www.youtube.com/watch?v=${encodeURIComponent(t.youtubeId)}&t=${Math.floor(t.startSec || 0)}s` : "");
}
function clipCard(t) {
  return `<article class="panel" data-clip="${esc(t.id)}">
    <h3 style="margin-top:0"><a href="#speakers:${encodeURIComponent(t.speakerSlug)}">${esc(t.speakerName)}</a></h3>
    ${badge(t)} <span class="tag tag-sky">${esc(t.speakingCapacity || t.speakerRole || "Role not recorded")}</span>
    ${eventInfo(t).why.map((why) => `<p class="sub">Parliamentary event: ${esc(why)} (unverified structured tag)</p>`).join("")}
    <p>${routeLink(`ep:${encodeURIComponent(t.meetingSlug)}`, `${t.date} · ${t.bodyName}`)} ${esc(t.hms || "")} · ${Math.round(t.durationSec || 0)} seconds</p>
    <p style="line-height:1.6">“${esc(String(t.text || "").slice(0, 450))}${String(t.text || "").length > 450 ? "…" : ""}”</p>
    ${t.stanceLabel ? `<p class="sub">Extracted speech label: ${esc(t.stanceLabel)}. This is not a recorded vote.</p>` : ""}
    <div class="btn-row">${external(clipUrl(t), "Open clip / video")}${t.videoTiming === "removed" ? "" : external(t.brandedMp4Url || t.directMp4Url, "Clip file")}</div>
    <details style="margin-top:12px"><summary>Full text and attribution note</summary><p>${esc(attribution(t).speakerVerificationNote)}</p><p style="white-space:pre-wrap">${esc(t.text)}</p></details>
  </article>`;
}
function card(kind, r) {
  if (kind === "clip") return clipCard(r);
  if (kind === "meeting") return `<article class="panel"><div class="kicker">${esc(r.date)} · ${esc(r.bodyName)}</div><h3>${routeLink(`ep:${encodeURIComponent(r.slug)}`, r.title)}</h3><p>${esc(r.logline)}</p><div class="btn-row">${external(r.minutesUrl, "Official minutes")}${external(r.agendaUrl, "Agenda")}</div></article>`;
  if (kind === "speaker") {
    const turns = DB.turns.filter((t) => t.speakerSlug === r.slug);
    const verified = turns.filter((t) => attribution(t).speakerConfirmed).length;
    return `<article class="panel"><h3>${routeLink(`speakers:${encodeURIComponent(r.slug)}`, r.name)}</h3><p>${esc(r.role)}</p><p>${fmt(turns.length)} attributed clips: ${fmt(verified)} verified, ${fmt(turns.length - verified)} unverified.</p><p class="sub">Open the meeting record for named roll-call entries. Speech labels are not votes.</p></article>`;
  }
  if (kind === "ordinance") return `<article class="panel"><span class="tag tag-violet">${esc(r.kind)}</span><h3>${routeLink(`ord:${encodeURIComponent(r.slug)}`, r.title)}</h3><p>${esc(r.firstDate)} → ${esc(r.lastDate)} · ${(r.readings || []).length} indexed readings</p></article>`;
  return `<article class="panel"><div class="kicker">${esc(r.date)} · ${esc(r.role)}</div><h3>${esc(r.title)}</h3><p>${esc(r.bodyName)} · ${esc(r.episodeTitle)}</p><div class="btn-row">${external(r.url, "Source document")}${routeLink(`ep:${encodeURIComponent(r.meetingSlug)}`, "Meeting")}</div><p class="sub">${r.ocr ? "Extracted text is indexed as available; metadata search does not search full OCR." : "No full OCR indexed."}</p>${r.sha1 ? `<details><summary>File fingerprint</summary><code>${esc(r.sha1)}</code></details>` : ""}</article>`;
}
function searchForm(view, value = "", filter = "") {
  return `<form id="recordSearch" class="toolbar" data-view="${view}" style="margin:18px 0"><label>Search <input class="input" name="query" value="${esc(value)}" placeholder='Words or &quot;exact phrase&quot;' maxlength="500"></label>${filter}<button class="btn btn-amber" type="submit">Search</button><button class="btn" type="button" data-reset="${view}">Reset</button></form>`;
}
function listing(view, title, kind, records, query, filters = "") {
  const s = state.get(view) || { query: "", page: 1 };
  const size = 24, pages = Math.max(1, Math.ceil(records.length / size));
  s.page = Math.min(s.page || 1, pages); state.set(view, s);
  return `<h1>${esc(title)}</h1>${searchForm(view, query, filters)}<p class="sub">${fmt(records.length)} results · ${query ? "BM25+ relevance order" : "Archive order"}. Quote phrases; words match at word boundaries, not inside other words.</p>
    <div class="grid-2">${records.slice((s.page - 1) * size, s.page * size).map((r) => card(kind, r)).join("") || '<div class="panel">No matching records in this archive.</div>'}</div>
    <div class="pagination-bar"><button class="btn" data-page="${s.page - 1}" data-view="${view}" ${s.page === 1 ? "disabled" : ""}>Previous</button><span>Page ${s.page} of ${pages}</span><button class="btn" data-page="${s.page + 1}" data-view="${view}" ${s.page === pages ? "disabled" : ""}>Next</button></div>`;
}
async function home() {
  const s = state.get("home") || { query: "", page: 1 }; state.set("home", s);
  let results = "";
  if (s.query.trim()) {
    const hits = tokenize(s.query).length ? searchCollections({ meeting: DB.episodes, clip: DB.turns, ordinance: DB.ordinances, document: await docs(), speaker: DB.speakers }, s.query) : [];
    results = `<h2>${fmt(hits.length)} ranked results</h2><div class="grid-2">${hits.slice(0, 50).map((h) => card(h.kind, h.record)).join("") || "No matching records."}</div>${hits.length > 50 ? "<p>Showing the top 50. Narrow the query or use a section.</p>" : ""}`;
  } else results = `<h2>Recent meetings</h2><div class="grid-2">${DB.episodes.slice().sort((a, b) => b.date.localeCompare(a.date)).slice(0, 6).map((e) => card("meeting", e)).join("") || "No meetings ingested."}</div>`;
  return `<section class="panel"><div class="kicker">${esc(DB.city.name)}, ${esc(DB.city.region)} · ${esc(DB.city.status)}</div><h1>${esc(DB.city.title)}</h1><p>${esc(DB.city.coverageNote)}</p><div class="stat-grid"><div class="stat-card"><div class="stat-big">${fmt(DB.episodes.length)}</div>meetings</div><div class="stat-card"><div class="stat-big">${fmt(DB.turns.length)}</div>attributed clips</div><div class="stat-card"><div class="stat-big">${fmt(DB.turns.filter((t) => !attribution(t).speakerConfirmed).length)}</div>unverified speaker attributions</div></div>${external(DB.city.officialUrl, "Official city website")} <span class="btn-row">${(DB.city.editions || []).map((e) => `<a class="btn" href="${href(e.url)}">${esc(e.title)}</a>`).join("")}</span></section>
    ${searchForm("home", s.query)}<p class="sub">${esc(SEARCH_METHOD)} Document search covers metadata, not full OCR.</p>${results}`;
}
function voteCard(v) {
  return `<article class="panel"><div class="kicker">${esc(v.result || "Outcome not recorded")} · ${v.rollCallVerified === true ? "source-checked roll call" : "unverified extracted vote record"}</div><p>${esc(v.excerpt)}</p>
    ${["yesNames", "noNames", "absentNames", "abstainNames", "recusedNames"].filter((key) => v[key]?.length).map((key) => `<p><b>${esc(key)} (source field):</b> ${esc(v[key].join(", "))}</p>`).join("")}
    ${v.unanimous ? '<p class="sub">The source marks unanimity; this is not used to infer any individual vote.</p>' : ""}${external(v.sourceUrl, `Source${v.sourcePage ? `, page ${v.sourcePage}` : ""}`)}</article>`;
}
async function meetingDetail(slug) {
  const e = DB.episodes.find((e) => e.slug === slug);
  if (!e) return "<h1>Meeting not found</h1>";
  const sh = (await season(e.season))[slug];
  if (!sh) throw new Error("Meeting is indexed but its season shard is missing.");
  return `<h1>${esc(e.title)}</h1><p>${esc(e.date)} · ${esc(e.bodyName)}</p><div class="btn-row">${external(e.minutesUrl, "Official minutes")}${external(e.agendaUrl, "Agenda")}${external(e.mp4Url || e.videoUrl, "Full meeting video")}</div><p>${esc(e.logline)}</p>
    <h2>Agenda items (${(sh.items || []).length})</h2><div class="grid-2">${(sh.items || []).map((i) => `<article class="panel"><span class="tag tag-sky">Item ${esc(i.itemNo)}</span><h3>${esc(i.title)}</h3><p>${esc(i.action)}</p>${i.sourcePage ? `<p>Source page ${esc(i.sourcePage)}</p>` : ""}</article>`).join("") || "No agenda items indexed."}</div>
    <h2>Recorded motions and votes</h2><p class="sub">${esc(VOTE_METHOD)}</p><div class="grid-2">${(sh.votes || []).map(voteCard).join("") || "No vote records indexed. This does not mean no vote occurred."}</div>
    <h2>Meeting documents</h2><div class="grid-2">${(sh.docs || []).map((d) => card("document", { ...d, meetingSlug: slug, date: e.date, bodyName: e.bodyName })).join("")}</div>
    <h2>Speaker clips</h2><div class="grid-2">${DB.turns.filter((t) => t.meetingSlug === slug).map(clipCard).join("") || "No clips ingested. Minutes are not a word-for-word transcript."}</div>`;
}
async function speakerDetail(slug) {
  const s = DB.speakers.find((s) => s.slug === slug);
  if (!s) return "<h1>Speaker not found</h1>";
  const votes = await rollCall(s), turns = DB.turns.filter((t) => t.speakerSlug === slug);
  return `<h1>${esc(s.name)}</h1><p>${esc(s.role)}</p><p>${fmt(turns.length)} attributed clips. Names must be checked against each clip's badge.</p>
    <h2>Named roll-call records (${votes.total})</h2><p class="sub">${esc(votes.method)}</p><p data-vote-coverage="${votes.coverage.status}">Shard loading: ${votes.coverage.status === "complete" ? "all indexed seasons loaded (not a claim of complete historical coverage)" : `partial — failed seasons: ${esc(votes.coverage.failedSeasons.join(", "))}`}</p>
    <div class="grid-2">${votes.records.map((v) => `<article class="panel"><span class="tag ${v.voteVerification === "verified" ? "tag-emerald" : "tag-amber"}">Extracted ${esc(v.extractedVote)} · ${esc(v.voteVerification)} vote extraction</span><h3>${routeLink(`ep:${encodeURIComponent(v.meeting)}`, `${v.date} · ${v.body}`)}</h3><p>${esc(v.excerpt)}</p><p class="sub">Matched source fields: ${esc(v.matchedFields.map((m) => `${m.field}: ${m.name}`).join("; "))}</p>${external(v.sourceUrl, `Official source${v.sourcePage ? `, page ${v.sourcePage}` : ""}`)}</article>`).join("") || "No unambiguously named choices were found in the loaded structured records. No vote is inferred."}</div>
    <h2>Attributed clips</h2><div class="grid-2">${turns.slice(0, 100).map(clipCard).join("") || "No video clips ingested for this person."}</div>`;
}
async function ordinanceDetail(slug) {
  const o = DB.ordinances.find((o) => o.slug === slug);
  if (!o) return "<h1>Ordinance not found</h1>";
  return `<h1>${esc(o.title)}</h1><p>${esc(o.kind)} · only the indexed readings below are claimed.</p><div class="grid-2">${(o.readings || []).map((r) => `<article class="panel"><h3>${esc(r.stage || r.reading)} · ${esc(r.date)}</h3><p>${esc(r.context)}</p>${r.meeting ? routeLink(`ep:${encodeURIComponent(r.meeting)}`, "Meeting record") : ""}</article>`).join("")}</div><h2>Related attributed clips</h2><div class="grid-2">${DB.turns.filter((t) => (t.ordinances || []).some((r) => r.slug === slug || r === slug)).slice(0, 50).map(clipCard).join("") || "No related clips indexed."}</div>`;
}
function eventsView() {
  const s = state.get("events") || { query: "", page: 1 }; state.set("events", s);
  const all = rankEvents(DB.turns), byId = new Map(all.map((r) => [r.t.id, r]));
  const rows = rankRecords("clip", DB.turns, s.query).filter((t) => byId.has(t.id));
  if (!s.query) rows.sort((a, b) => byId.get(a.id).rank - byId.get(b.id).rank);
  const body = listing("events", "Parliamentary events", "clip", rows, s.query);
  return `<section class="panel"><p>${esc(EVENT_METHOD)}</p><p>Only playable, non-removed, non-diarized windows are included. An event tag does not verify the speaker's identity or imply misconduct.</p></section>${body}`;
}
async function sourcesView() {
  const p = DB.provenance ||= await json("data/provenance_videos.json");
  return `<h1>Sources and coverage</h1><section class="panel"><p>${esc(DB.city.coverageNote)}</p><p>Speaker attribution requires an explicit verification flag. Speech positions are not votes. Automated event and vote extractions may be wrong; check original records.</p>${external(DB.city.officialUrl, "Official city website")}</section>
    ${(p.sources || []).map((s) => `<article class="panel"><h2>${esc(s.title)}</h2><p>${esc(s.note)}</p>${external(s.url, "Original source")}${s.sha256 ? `<p>SHA-256: <code style="overflow-wrap:anywhere">${esc(s.sha256)}</code></p>` : ""}</article>`).join("")}
    <h2>Provenance films</h2><div class="grid-2">${(p.masterFilms || []).map((f) => `<article class="panel"><h3>${esc(f.title)}</h3><p>${esc(f.description)}</p>${external(f.cdnUrl || (f.pagesUrl ? new URL(f.pagesUrl, new URL(BASE, location.href)).href : ""), "Provenance film")}</article>`).join("") || "No provenance films are part of this edition."}</div>`;
}
async function viewHtml(route, key) {
  const s = state.get(route) || { query: "", page: 1, year: "", body: "" }; state.set(route, s);
  if (route === "home") return home();
  if (route === "ep") return meetingDetail(key);
  if (route === "speakers" && key) return speakerDetail(key);
  if (route === "ord") return ordinanceDetail(key);
  if (route === "events" || route === "heated") return eventsView();
  if (route === "provenance") return sourcesView();
  if (route === "episodes") {
    const rows = rankRecords("meeting", DB.episodes, s.query).filter((e) => (!s.year || String(e.season) === s.year) && (!s.body || e.bodyName === s.body));
    if (!s.query) rows.sort((a, b) => b.date.localeCompare(a.date));
    const select = (name, label, values) => `<label>${label} <select name="${name}" class="input"><option value="">All</option>${values.map((v) => `<option value="${esc(v)}" ${String(s[name]) === String(v) ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>`;
    return listing(route, `${DB.city.name} meetings`, "meeting", rows, s.query, select("year", "Year", [...new Set(DB.episodes.map((e) => e.season))].sort().reverse()) + select("body", "Body", [...new Set(DB.episodes.map((e) => e.bodyName))]));
  }
  if (route === "speakers") return listing(route, "Attributed speaker clips", "clip", rankRecords("clip", DB.turns, s.query), s.query);
  if (route === "cast" || route === "osint") return listing("cast", "Public meeting participants — not personal dossiers", "speaker", rankRecords("speaker", DB.speakers, s.query), s.query);
  if (route === "ordinances") return listing(route, "Indexed ordinances", "ordinance", rankRecords("ordinance", DB.ordinances, s.query), s.query);
  if (route === "foundry") return listing(route, "Meeting documents (metadata search)", "document", rankRecords("document", await docs(), s.query), s.query);
  return home();
}
async function renderRoute() {
  const version = ++renderVersion;
  const [route = "home", ...rest] = location.hash.replace(/^#/, "").split(":");
  root.innerHTML = '<div class="loading-shell">Loading public records…</div>';
  try {
    const body = await viewHtml(route || "home", decodeURIComponent(rest.join(":")));
    if (version !== renderVersion) return;
    root.innerHTML = body;
    document.querySelectorAll("#mainNav [data-nav]").forEach((b) => b.classList.toggle("active", b.dataset.nav === route || (route === "ep" && b.dataset.nav === "episodes") || (route === "ord" && b.dataset.nav === "ordinances")));
  } catch (e) { if (version === renderVersion) root.innerHTML = `<section class="panel"><h1>Record unavailable</h1><p>${esc(e.message)}</p><p>Missing records have not been replaced with invented content. Try again later.</p></section>`; }
}
document.addEventListener("submit", (e) => {
  if (e.target.id !== "recordSearch") return;
  e.preventDefault();
  const values = Object.fromEntries(new FormData(e.target));
  state.set(e.target.dataset.view, { ...values, page: 1 });
  void renderRoute();
});
document.addEventListener("click", (e) => {
  const page = e.target.closest("[data-page]"), reset = e.target.closest("[data-reset]"), nav = e.target.closest("[data-nav]");
  if (page) { const s = state.get(page.dataset.view); s.page = Number(page.dataset.page); void renderRoute(); window.scrollTo(0, 0); }
  if (reset) { state.set(reset.dataset.reset, { query: "", page: 1 }); void renderRoute(); }
  if (nav) { e.preventDefault(); if (location.hash === `#${nav.dataset.nav}`) void renderRoute(); else location.hash = nav.dataset.nav; }
});
window.addEventListener("hashchange", () => void renderRoute());
async function boot() {
  const [city, episodes, turns, speakers, ordinances] = await Promise.all([json("data/city.json"), json("data/episodes_index.json"), json("data/speaker_turns.json"), json("data/speakers_directory.json"), json("data/ordinances.json")]);
  if (!city.id || !city.name) throw new Error("Missing city identity; refusing to relabel another city's records.");
  Object.assign(DB, { city, episodes, turns, speakers, ordinances });
  document.title = `${city.title} · ${city.name} public records`;
  document.querySelector(".brand-title").textContent = city.title;
  document.querySelector(".brand-sub").textContent = `${city.name}, ${city.region} · public meeting records`;
  document.getElementById("siteFooter").textContent = `${city.name} public meeting records. ${city.coverageNote} Not legal advice.`;
  await renderRoute();
}
boot().catch((e) => { root.innerHTML = `<section class="panel"><h1>Archive unavailable</h1><p>${esc(e.message)}</p></section>`; });
