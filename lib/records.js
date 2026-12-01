// Shared public-record rules. Keep this file identical to the static viewer's lib/records.js.
export function speakerVerification(t) {
  return t.speakerAttributionVerified === true && t.videoTiming !== "diarized_window" ? "verified" : "unverified";
}

export function attribution(t) {
  const verified = speakerVerification(t) === "verified";
  return {
    speakerConfirmed: verified,
    speakerVerification: verified ? "verified" : "unverified",
    speakerVerificationNote: verified ? "The source explicitly marks this speaker attribution as verified."
      : t.speakerUnverifiedReason || (t.videoTiming === "diarized_window" ? t.videoTimingNote : "") || "No explicit speaker-attribution verification is recorded. Do not treat the displayed name as confirmed.",
  };
}

const DOSSIER_FIELDS = new Set(["osint", "dossier", "dossiers", "personalProfiles", "verifiedProfiles", "publicProfiles", "homeAddress", "dateOfBirth"]);
export function withoutDossiers(value) {
  if (Array.isArray(value)) return value.map(withoutDossiers);
  if (!value || typeof value !== "object") return value;
  return Object.fromEntries(Object.entries(value).filter(([key]) => !DOSSIER_FIELDS.has(key)).map(([key, item]) => [key, withoutDossiers(item)]));
}

export const EVENT_LABELS = {
  point_of_order: "The record marks a point of order",
  time_limit: "The record marks the end of allotted speaking time",
  motion: "The record marks a motion",
  recess: "The record marks a recess",
  adjournment: "The record marks an adjournment",
  roll_call: "The record marks a roll call",
};
export const EVENT_METHOD = "One point per distinct structured parliamentary-event type. Stance, emotion, impact scores and provocative words never affect inclusion or rank. Event tags are not independently verified.";

export function eventInfo(t) {
  const types = new Set();
  if (t.pointOfOrderType === "Chair ended the speaker's time") types.add("time_limit");
  else if (t.hasPointOfOrder === true || t.pointOfOrderType) types.add("point_of_order");
  for (const event of t.parliamentaryEvents || []) {
    const type = typeof event === "string" ? event : event.type;
    if (Object.hasOwn(EVENT_LABELS, type)) types.add(type);
  }
  const events = [...types].sort();
  return { score: events.length, events, why: events.map((type) => EVENT_LABELS[type]) };
}

export function rankEvents(turns) {
  const groups = new Map();
  const quality = (t) => (speakerVerification(t) === "verified" ? 4 : 0) + (t.verifiedClip === true ? 2 : 0) + (t.brandedMp4Url ? 1 : 0);
  for (const t of turns) {
    if (t.videoTiming === "removed" || t.videoTiming === "diarized_window") continue;
    if (!(t.brandedMp4Url || t.directMp4Url || t.sourceMeetingMp4Url || t.youtubeId)) continue;
    const event = eventInfo(t);
    if (!event.score) continue;
    // Only identical windows/types are duplicates; never merge different speakers' event explanations.
    const key = [t.meetingSlug, t.startSec, t.endSec, event.events.join(",")].join("|");
    const previous = groups.get(key);
    if (!previous || quality(t) > quality(previous.t)) groups.set(key, { t, event });
  }
  return [...groups.values()]
    .sort((a, b) => b.event.score - a.event.score || String(b.t.date || "").localeCompare(String(a.t.date || "")) || (a.t.startSec || 0) - (b.t.startSec || 0) || String(a.t.id).localeCompare(String(b.t.id)))
    .map((row, index) => ({ ...row, rank: index + 1 }));
}

export function canonicalName(name) {
  return String(name || "").normalize("NFKC").toLowerCase()
    .replace(/[’'`]/g, "")
    .replace(/^(?:(?:dr|mr|mrs|ms|mayor|councilor|councillor|councilman|councilwoman)\.?\s+)+/u, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}

function voterResolver(speakers) {
  const officials = speakers.filter((s) => s.canVote === true || /\b(council|mayor|commissioner|trustee|alderperson|alderman)\b/i.test(s.role || ""));
  const unique = (list) => list.length === 1 ? list[0].slug : null;
  return (name) => {
    if (typeof name !== "string" || !name.trim()) return null;
    const bySlug = officials.filter((s) => s.slug === name);
    if (bySlug.length) return unique(bySlug);
    const key = canonicalName(name);
    const full = officials.filter((s) => canonicalName(s.name) === key);
    if (full.length) return unique(full);
    // Surname-only source fields are accepted only when unambiguous among the official roster.
    return unique(officials.filter((s) => canonicalName(s.lastName || canonicalName(s.name).split(" ").at(-1)) === key));
  };
}

const VOTE_FIELDS = { yesNames: "aye", ayeNames: "aye", noNames: "no", abstainNames: "abstain", absentNames: "absent", recusedNames: "recused" };
const CHOICES = new Set(Object.values(VOTE_FIELDS));
export const VOTE_METHOD = "Only explicit named choices in season shard.votes are included. Speaking for/against, a motion's outcome, attendance and unanimous totals are never converted into an individual's vote. Legacy extracted vote fields are unverified; an excerpt may contain several motions. Check the linked official minutes.";

export function speakerRollCall(speaker, speakers, episodes, seasons, failedSeasons = []) {
  const resolve = voterResolver(speakers);
  const records = [];
  for (const e of episodes) {
    const shard = seasons.get(e.season)?.[e.slug];
    for (const [index, vote] of (shard?.votes || []).entries()) {
      const named = [];
      for (const [field, choice] of Object.entries(VOTE_FIELDS)) {
        for (const name of vote[field] || []) if (resolve(name) === speaker.slug) named.push({ choice, field, name });
      }
      for (const entry of vote.rollCall || []) {
        if (CHOICES.has(entry.vote) && resolve(entry.speakerSlug || entry.name) === speaker.slug) named.push({ choice: entry.vote, field: "rollCall", name: entry.name || entry.speakerSlug });
      }
      if (!named.length) continue;
      const choices = [...new Set(named.map((n) => n.choice))];
      const verified = choices.length === 1 && vote.rollCallVerified === true && Boolean(vote.sourceUrl && vote.sourcePage);
      records.push({
        meeting: e.slug, date: e.date, body: e.bodyName, voteIndex: vote.idx ?? index,
        recordedVote: verified ? choices[0] : "unverified",
        extractedVote: choices.length === 1 ? choices[0] : "conflicting",
        voteVerification: verified ? "verified" : "unverified",
        matchedFields: named, result: vote.result, excerpt: vote.excerpt,
        source: vote.source || "season shard.votes", sourceUrl: vote.sourceUrl || e.minutesUrl || undefined,
        sourcePage: vote.sourcePage, sourceRecord: vote,
      });
    }
  }
  records.sort((a, b) => String(b.date).localeCompare(String(a.date)) || a.voteIndex - b.voteIndex);
  return {
    total: records.length,
    coverage: { status: failedSeasons.length ? "partial" : "complete", seasonsRequested: [...new Set(episodes.map((e) => e.season))].sort(), failedSeasons },
    method: VOTE_METHOD,
    records,
  };
}
