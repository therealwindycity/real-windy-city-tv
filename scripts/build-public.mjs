// Only this allowlisted, sanitized directory is deployable. Never publish the repository root.
import { readFile, writeFile, mkdir, readdir, cp, rm, access } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { attribution, withoutDossiers } from "../lib/records.js";

const root = fileURLToPath(new URL("../", import.meta.url));
const output = path.join(root, "dist");
const marker = path.join(output, ".rwc-public-build");
try {
  await access(output);
  try { await access(marker); } catch { throw new Error("Refusing to replace an unrecognized dist directory."); }
  await rm(output, { recursive: true });
} catch (e) { if (e.code !== "ENOENT") throw e; }
await mkdir(output, { recursive: true });
await writeFile(marker, "Generated public records only. Rebuild with npm run build.\n");
const files = ["city.json", "episodes_index.json", "speaker_turns.json", "speakers_directory.json", "ordinances.json", "documents_compact.json", "people.json", "featured.json", "provenance_videos.json"];
const json = async (p) => JSON.parse(await readFile(p, "utf8"));
function sanitize(value) {
  const clean = withoutDossiers(value);
  function visit(v) {
    if (Array.isArray(v)) return v.map(visit);
    if (!v || typeof v !== "object") return v;
    // Redundant cross-person analytics are not part of the public record template.
    delete v.speakerAnalytics;
    if (v.slug && v.name) delete v.analytics;
    for (const [key, item] of Object.entries(v)) v[key] = visit(item);
    if (v.speakerName && v.speakerSlug) Object.assign(v, attribution(v));
    return v;
  }
  return visit(clean);
}
async function media(src, dest) {
  for (const item of await readdir(src, { withFileTypes: true })) {
    if (item.isDirectory()) await media(path.join(src, item.name), path.join(dest, item.name));
    else if (/\.(mp4|webm|jpg|jpeg|png|vtt)$/i.test(item.name)) {
      await mkdir(dest, { recursive: true });
      await cp(path.join(src, item.name), path.join(dest, item.name));
    }
  }
}
async function buildEdition(data, dest, expectedCity) {
  const city = await json(path.join(data, "city.json"));
  if (city.id !== expectedCity) throw new Error("City identity does not match the edition; refusing to relabel records.");
  await mkdir(path.join(dest, "data/seasons"), { recursive: true });
  for (const name of ["index.html", "app.js", "styles.css"]) await cp(path.join(root, name), path.join(dest, name));
  for (const name of ["lib", "vendor"]) await cp(path.join(root, name), path.join(dest, name), { recursive: true });
  for (const name of files) await writeFile(path.join(dest, "data", name), JSON.stringify(sanitize(await json(path.join(data, name)))) + "\n");
  const episodes = await json(path.join(data, "episodes_index.json"));
  const seasons = [...new Set(episodes.map((e) => e.season))];
  for (const year of seasons) {
    const shard = await json(path.join(data, `seasons/${year}.json`));
    for (const e of episodes.filter((e) => e.season === year)) if (!shard[e.slug]) throw new Error(`Missing indexed meeting shard: ${expectedCity}/${e.slug}`);
    await writeFile(path.join(dest, `data/seasons/${year}.json`), JSON.stringify(sanitize(shard)) + "\n");
  }
  await writeFile(path.join(dest, ".nojekyll"), "");
  return { city: city.id, meetings: episodes.length, seasons: seasons.length };
}
const editions = [await buildEdition(path.join(root, "data"), output, "cheyenne")];
await media(path.join(root, "provenance"), path.join(output, "provenance"));
editions.push(await buildEdition(path.join(root, "cities/laramie/data"), path.join(output, "cities/laramie"), "laramie"));
await writeFile(path.join(output, "build-manifest.json"), JSON.stringify({ template: "static-shards-read-only-mcp", editions, excluded: ["osint_entities.json", "personal profile analytics", "nextjs-postgres-foundry", "legacy generators", "admin credentials and endpoints"] }, null, 2) + "\n");
console.log(JSON.stringify({ output, editions }, null, 2));
