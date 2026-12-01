import MiniSearch from "../vendor/minisearch.js";

// Shared with the static viewer, except for the vendored MiniSearch import above.
export const SEARCH_METHOD = "MiniSearch BM25+; all query words required; quoted phrases must be contiguous within one field; exact Unicode word boundaries; no prefix or fuzzy matching.";
export const tokenize = (text) => String(text ?? "").normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];

export function parseQuery(query) {
  const phrases = [];
  const words = [];
  for (const match of String(query || "").matchAll(/"([^"]*)"|([^\"]+)/g)) {
    const tokens = tokenize(match[1] ?? match[2]);
    words.push(...tokens);
    if (match[1] !== undefined && tokens.length) phrases.push(tokens);
  }
  return { terms: [...new Set(words)], phrases };
}

function containsPhrase(tokens, phrase) {
  return tokens.some((_, start) => phrase.every((term, offset) => tokens[start + offset] === term));
}
function matchesParsed(fields, parsed) {
  const tokens = fields.map(tokenize);
  const words = new Set(tokens.flat());
  return parsed.terms.every((term) => words.has(term)) && parsed.phrases.every((phrase) => tokens.some((field) => containsPhrase(field, phrase)));
}
export function matchesQuery(text, query) {
  return matchesParsed([String(text ?? "")], parseQuery(query));
}

function fieldsFor(kind, r) {
  switch (kind) {
    case "meeting": return { title: r.title || "", text: r.logline || "", meta: [r.bodyName, r.date, ...(r.tags || [])].join(" ") };
    case "clip": return { title: r.speakerName || "", text: r.text || "", meta: [r.bodyName, r.date, r.speakerRole, r.speakingCapacity].join(" ") };
    case "speaker": return { title: r.name || "", text: r.role || "", meta: r.slug || "" };
    case "ordinance": return { title: r.title || "", text: r.kind || "", meta: [r.firstDate, r.lastDate].join(" ") };
    case "document": return { title: r.title || "", text: r.episodeTitle || "", meta: [r.bodyName, r.date, r.role, r.sha1].join(" ") };
    case "person": return { title: r.name || "", text: r.role || "", meta: "" };
    case "provenance": return { title: [r.key, r.item].join(" "), text: r.how || "", meta: r.chTitle || "" };
    case "comment": return { title: [r.page, r.element].join(" "), text: r.comment || "", meta: r.author || "" };
    default: throw new Error(`Unknown search record kind: ${kind}`);
  }
}

export function createRecordSearch(collections) {
  const rows = [];
  for (const [kind, records] of Object.entries(collections)) {
    for (const record of records) rows.push({ id: rows.length, kind, record, ...fieldsFor(kind, record) });
  }
  const index = new MiniSearch({
    fields: ["title", "text", "meta"], tokenize, processTerm: (term) => term,
    searchOptions: { combineWith: "AND", prefix: false, fuzzy: false, boost: { title: 2, text: 1, meta: 1 } },
  });
  index.addAll(rows);
  return {
    search(query, predicate = () => true) {
      const parsed = parseQuery(query);
      if (!parsed.terms.length) return String(query || "").trim() ? [] : rows.filter((r) => predicate(r.record, r.kind)).map((r) => ({ record: r.record, kind: r.kind, score: 0 }));
      return index.search(parsed.terms.join(" "))
        .map((hit) => ({ row: rows[hit.id], score: hit.score }))
        .filter(({ row }) => predicate(row.record, row.kind) && matchesParsed([row.title, row.text, row.meta], parsed))
        .map(({ row, score }) => ({ record: row.record, kind: row.kind, score }));
    },
  };
}

const indexes = new WeakMap();
export function rankRecords(kind, records, query) {
  let byKind = indexes.get(records);
  if (!byKind) { byKind = new Map(); indexes.set(records, byKind); }
  if (!byKind.has(kind)) byKind.set(kind, createRecordSearch({ [kind]: records }));
  return byKind.get(kind).search(query).map((hit) => hit.record);
}

let combined;
export function searchCollections(collections, query) {
  const entries = Object.entries(collections);
  if (!combined || entries.length !== combined.entries.length || entries.some(([kind, records], i) => kind !== combined.entries[i][0] || records !== combined.entries[i][1])) {
    combined = { entries, index: createRecordSearch(collections) };
  }
  return combined.index.search(query);
}
