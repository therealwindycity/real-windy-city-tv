#!/usr/bin/env python3
"""Copy the Richard Johnson speaker fix from the published site data into the app's seed data.

usage: apply_johnson_split_to_seed.py <site-data-dir> [seed-dir]
Matches clips by id (the seed and the site share clip ids), copies the corrected speaker
slug/name/role, then recomputes the seed directory rows for every speaker that changed.
Safe to run more than once.
"""
import collections, json, sys
from pathlib import Path

site = Path(sys.argv[1])
seed = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "data" / "seed"
fixed = {t["id"]: t for t in json.load(open(site / "speaker_turns.json")) if t.get("speakerReassignedFrom") or t.get("attributionNote")}
site_dir = {d["slug"]: d for d in json.load(open(site / "speakers_directory.json"))}

turns = json.load(open(seed / "speaker_turns.json"))
touched = set()
n = 0
for t in turns:
    f = fixed.get(t["id"])
    if not f or t.get("meetingSlug") != f.get("meetingSlug"):
        continue
    if t["speakerSlug"] != f["speakerSlug"] or t.get("speakerName") != f["speakerName"] or t.get("speakerRole") != f.get("speakerRole"):
        touched |= {t["speakerSlug"], f["speakerSlug"]}
        t.update(speakerSlug=f["speakerSlug"], speakerName=f["speakerName"], speakerRole=f.get("speakerRole", t.get("speakerRole")))
        if f.get("speakerReassignedFrom"):
            t["speakerReassignedFrom"] = f["speakerReassignedFrom"]
        t["attributionNote"] = f.get("attributionNote", "")
        n += 1
json.dump(turns, open(seed / "speaker_turns.json", "w"), ensure_ascii=False)

by = collections.defaultdict(list)
for t in turns:
    by[t["speakerSlug"]].append(t)
dirl = json.load(open(seed / "speakers_directory.json"))
dmap = {d["slug"]: d for d in dirl}
for slug in sorted(touched):
    ts = by.get(slug, [])
    if not ts:
        if slug in dmap:
            dirl.remove(dmap.pop(slug))
        continue
    d = dmap.get(slug)
    if d is None:
        d = {"slug": slug, "name": ts[0]["speakerName"], "role": ts[0].get("speakerRole", ""), "speakerZipUrls": [], "compilationReels": []}
        dirl.append(d); dmap[slug] = d
    emo = collections.Counter(t.get("emotion") or "neutral" for t in ts)
    themes = collections.Counter(th for t in ts for th in (t.get("themes") or []))
    ords = sorted({(o.get("slug") if isinstance(o, dict) else o) for t in ts for o in (t.get("ordinances") or [])} - {None})
    dates = sorted(t["date"] for t in ts if t.get("date"))
    d.update(
        name=ts[0]["speakerName"],
        role=(site_dir.get(slug) or {}).get("role") or ts[0].get("speakerRole", d.get("role", "")),
        turnCount=len(ts), meetingCount=len({t["meetingSlug"] for t in ts}),
        totalDurationSec=round(sum(t.get("durationSec") or 0 for t in ts), 1),
        firstDate=dates[0] if dates else None, lastDate=dates[-1] if dates else None,
        topThemes=[k for k, _ in themes.most_common(4)], dominantEmotion=emo.most_common(1)[0][0], emotions=dict(emo),
        maxImpactScore=max((t.get("impactScore") or 0) for t in ts), ordinanceCount=len(ords), ordinanceSlugs=ords,
        directClipCount=sum(1 for t in ts if t.get("directMp4Url")),
    )
dirl.sort(key=lambda d: -d.get("turnCount", 0))
json.dump(dirl, open(seed / "speakers_directory.json", "w"), ensure_ascii=False)
print(f"seed: relabelled {n} clips; refreshed {len(touched)} speaker rows")
for slug in sorted(touched):
    print(f"  {slug:24s} {len(by.get(slug, [])) or 'removed'}")
