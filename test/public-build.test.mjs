import test from "node:test";
import assert from "node:assert/strict";
import { readFile, readdir, access } from "node:fs/promises";
import { attribution, speakerRollCall } from "../lib/records.js";
import { rankRecords } from "../lib/search.js";
const root = new URL("../", import.meta.url);
const json = async (name) => JSON.parse(await readFile(new URL(name, root), "utf8"));

test("all 1,910 unset legacy attributions are explicitly unverified", async () => {
  const turns = await json("data/speaker_turns.json");
  const unset = turns.filter((t) => !Object.hasOwn(t, "speakerAttributionVerified"));
  assert.equal(unset.length, 1910); // 1,960 less 24 editorial cards moved out and 26 relabelled unattributed (explicit false)
  assert.ok(unset.every((t) => attribution(t).speakerVerification === "unverified"));
  const published = await json("dist/data/speaker_turns.json");
  assert.ok(published.every((t) => ["verified", "unverified"].includes(t.speakerVerification)));
  assert.equal(turns.filter((t) => t.speakerAttributionVerified === true).length, 10);
  // Three explicit true flags contradict diarized-window timing and must still fail closed.
  assert.equal(published.filter((t) => t.speakerVerification === "verified").length, 7);
  assert.ok(published.filter((t) => t.videoTiming === "diarized_window").every((t) => t.speakerVerification === "unverified"));
});
test("public artifact excludes dossier files, nested profiles, legacy shells and credentials", async () => {
  for (const path of ["dist/data/osint_entities.json", "dist/nextjs-postgres-foundry", "dist/.git", "dist/.env", "dist/admin-server.js", "dist/scripts/generate_full_db.py"]) await assert.rejects(access(new URL(path, root)));
  async function scan(dir) {
    for (const entry of await readdir(new URL(dir, root), { withFileTypes: true })) {
      if (entry.isDirectory()) await scan(`${dir}/${entry.name}`);
      else if (entry.name.endsWith(".json")) {
        const raw = await readFile(new URL(`${dir}/${entry.name}`, root), "utf8");
        assert.doesNotMatch(raw, /"(?:osint|dossier|homeAddress|dateOfBirth|speakerAnalytics)"\s*:/);
        assert.doesNotMatch(raw, /github_pat_[A-Za-z0-9_]+/);
      }
    }
  }
  await scan("dist");
});
test("Laramie has its own actual minutes, seven motions, five roll calls and no invented clips", async () => {
  const base = "cities/laramie/data/";
  const city = await json(base + "city.json"), episodes = await json(base + "episodes_index.json"), speakers = await json(base + "speakers_directory.json"), seasons = await json(base + "seasons/2026.json");
  assert.equal(city.id, "laramie");
  assert.equal(episodes.length, 1);
  assert.match(episodes[0].minutesUrl, /^https:\/\/www\.cityoflaramie\.org\//);
  assert.equal(seasons[episodes[0].slug].votes.length, 7);
  assert.equal((await json(base + "speaker_turns.json")).length, 0);
  const votes = speakerRollCall(speakers.find((s) => s.lastName === "Fried"), speakers, episodes, new Map([[2026, seasons]]));
  assert.equal(votes.total, 5);
  assert.ok(votes.records.every((r) => r.extractedVote === "aye" && r.recordedVote === "unverified" && r.sourcePage && r.voteVerification === "unverified"));
  assert.match(rankRecords("meeting", episodes, '"Laramie City Council"')[0].title, /Laramie/);
  assert.match((await json("dist/cities/laramie/data/city.json")).coverageNote, /Limited pilot/);
});
