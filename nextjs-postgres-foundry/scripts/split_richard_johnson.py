#!/usr/bin/env python3
"""Split the mixed "Richard Johnson" speaker profile (and fix the 2-clip "John Johnson" one).

Automatic voice grouping had put 113 clips under Johnson's name. Reading every transcript by hand
(2026-11-30) showed most were someone else: the mayor running the meeting ("seconded by Mr. Johnson,
all those in favor..."), the clerk calling the roll ("Mr. Johnson — present"), staff answering his
questions, or other council members. Only the clips where Johnson himself speaks stay with him.

Who presides: Mayor Marian Orr (2017–2020 council meetings), Mayor Patrick Collins (2021+ council
meetings); committee chairs and anyone not certain go to "Unidentified Speaker".  The roll call is the
City Clerk (Kris Jones, 2018–2024).  Council members recognised with the "Mayor — Mr. X" pattern get X.

Johnson's real record (Ballotpedia, City of Cheyenne): Ward III council member 2015–2019 and
2021–2025 (lost re-election Nov 2024), council president in 2023; afterwards he speaks as a resident.

Works on the PUBLISHED site data folder (speaker_turns.json, seasons/*.json, speakers_directory.json,
osint_entities.json).  Idempotent.  Usage: split_richard_johnson.py <site>/data
"""
import json, sys, re
from collections import Counter, defaultdict
from pathlib import Path

D = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
RJ_ROLE = "Council Member (Ward III, 2015–2019 & 2021–2025; Council President 2023)"

KEEP = {  # Richard Johnson really speaking
    732: "He asks staff to define a bus route; staff answers.",
    746: "Speaks about his 'outburst last time' on downtown parking; Mr. Cook then agrees with 'what Mr. Johnson said'.",
    770: "Asks about the funding for the radio lease; staff replies 'Mr. Johnson, the funding mechanism would be…'.",
    819: "Asks about liquor-license stings; the reply is addressed to 'Mr. Johnson'.",
    852: "Introduces himself: 'Richard Johnson, 612 McGovern' (speaking as a resident, between terms).",
    1017: "Recognised as 'Mr. Johnson', moves to amend the budget for council professional development.",
    1121: "Asks the city engineer about his amendment; reply goes 'through you to Councilman Johnson'.",
    1134: "Explains the item he asked to add to the work-session agenda.",
    1182: "Says he will vote no on a third postponement; the clerk then records 'Mr. Johnson is a no'.",
    1186: "Introduces himself: 'Richard Johnson, Ward 3, Cheyenne City Council'.",
    1251: "Asks about the remaining $47,446; staff answers 'Mr. Johnson, I can answer that'.",
    1254: "Asks whether the ordinance goes through two readings; answered 'through you to Councilman Johnson'.",
    1291: "Asks when the airport building will be flagged; answered 'through you to Mr. Johnson'.",
    1300: "Recognised as 'Mr. Johnson', comments on the substitute ordinance.",
    474: "Introduces himself: 'Richard Johnson, 612 McGovern' (speaking as a resident).",
}
RESIDENT = {852, 474}
SELF_INTRO = {852, 1186, 474}

ORR, COLLINS, CLERK, UNID = "mayor-marian-orr", "mayor-patrick-collins", "kris-jones", "unidentified-speaker"
MOVE = {}
for i in [678, 679, 681, 691, 693, 699, 701, 705, 708, 714, 715, 719, 722, 725, 727, 737, 738, 741, 781, 783, 784,
          794, 804, 805, 807, 814, 816, 829, 831, 832, 834]:
    MOVE[i] = (ORR, "The mayor running the meeting (calls the meeting to order, takes motions and votes).")
for i in [922, 1176, 1183, 1195, 1201, 1211, 1225, 1228, 1229, 1247, 1248, 1249, 1294, 1406, 1412, 1449, 1458]:
    MOVE[i] = (COLLINS, "The mayor running the meeting (calls the meeting to order, takes motions and votes).")
for i in [726, 749, 756, 766, 777, 786, 803, 835, 1265, 1316]:
    MOVE[i] = (CLERK, "The City Clerk calling the roll / recording the vote.")
MOVE[747] = ("bryan-cook", "Recognised as 'Mr. Cook'; says he shares 'the same thoughts that Mr. Johnson does'.")
MOVE[1032] = ("tom-segrave", "Recognised by the mayor as 'Councilman Segrave'.")
MOVE[1344] = ("pete-laybourn", "Recognised as 'Mr. Laybourn'; recalls starting the Greenway along Crow Creek 34 years ago.")
MOVE[1416] = ("dr-mark-rinne", "Recognised by the mayor as 'Dr. Rinne'.")
MOVE[1214] = ("seth-lloyd", "Continues the staff explanation Seth Lloyd began in the previous clip.")
JJ_ROLE = "Business owner (1734 Partners; Capital City Hospitality)"
MOVE[2431] = ("john-johnson", "Speaks for Capital City Hospitality, the company he formed for the old Big Lots building; the "
              "minutes and his own introductions ('I'm John Johnson, representing Capitol City Hospitality') confirm the name.")
for i, why in {
    700: "A council member making a motion, then the chair; mixed.",
    717: "Johnson defers to staff, who then explain the substitute.",
    730: "The clerk recording a vote, then another speaker.",
    745: "A council member reading a motion, then the chair.",
    748: "A police department staff member answering questions.",
    762: "A public commenter (a member of the Cheyenne Guitar Society) — not Johnson.",
    763: "The same public commenter, mentioning a photo from Richard Johnson.",
    764: "The same public commenter ('courtesy of Richard Johnson, City Council person').",
    771: "Staff answering Johnson ('Thank you, Mr. Johnson. To clarify…').",
    772: "Staff explaining the radio lease.",
    774: "A council member moving, then the chair.",
    792: "A representative of an event organisation answering questions.",
    795: "A Wyoming Main Street board member presenting Johnson's award.",
    796: "The same presenter reading the award citation.",
    808: "The chair and another council member.",
    810: "The chair, then Councilman Luna.",
    823: "Scott Meyer of AEI Music Productions (public comment).",
    825: "The chair, then another council member moving to amend.",
    826: "Another council member, then the chair.",
    839: "A short exchange with an applicant; speaker unclear.",
    863: "The Finance Committee chair opening the meeting.",
    1179: "A public commenter, then the mayor; Johnson only asks a question at the very end.",
    1192: "The Public Services Committee chair.",
    1213: "The mayor, a short question from Johnson, then Seth Lloyd of Planning.",
    1235: "The Finance Committee chair.",
    1257: "Another council member 'piggybacking on what Mr. Johnson was discussing'.",
    1364: "A council member questioning the transit director; not identified.",
    1394: "The chair opening a work session.",
    1395: "Council members troubleshooting Johnson's video-call audio.",
    1409: "The Finance Committee chair opening the meeting.",
    1423: "The Finance Committee chair opening the meeting.",
    1426: "A fire/building department official answering questions.",
    1968: "A speaker at a council-vacancy interview (2026); not Johnson.",
    502: "A public commenter thanked as 'Mr. Johnson' — first name not given, so not assumed to be Richard.",
}.items():
    MOVE[i] = (UNID, why)

assert not set(MOVE) & set(KEEP)

turns = json.loads((D / "speaker_turns.json").read_text())
directory = json.loads((D / "speakers_directory.json").read_text())
dirmap = {s["slug"]: s for s in directory}
ids_now = {t["id"] for t in turns if t["speakerSlug"] in ("richard-johnson", "john-johnson")}
unknown = ids_now - set(KEEP) - set(MOVE)
if unknown:
    sys.exit(f"Unreviewed Johnson clips: {sorted(unknown)}")

# template per target speaker: capacity / org / role from one of their existing clips
tmpl = {"john-johnson": {"speakingCapacity": "Contractor or applicant", "representingOrg": "Capital City Hospitality, LLC"}}
if "john-johnson" in dirmap:
    dirmap["john-johnson"]["role"] = JJ_ROLE
for t in turns:
    if t["speakerSlug"] not in tmpl and t["id"] not in MOVE and t["id"] not in KEEP:
        tmpl[t["speakerSlug"]] = t


def relabel(t):
    i = t["id"]
    if i in KEEP:
        t.update(speakerSlug="richard-johnson", speakerName="Richard Johnson", speakerRole=RJ_ROLE,
                 attributionNote="Checked by reading the transcript: " + KEEP[i])
        if i in RESIDENT:
            t.update(speakingCapacity="Resident", representingOrg="Speaking for himself (resident)")
        else:
            t.update(speakingCapacity="Elected official", representingOrg="City of Cheyenne (Council Member, Ward III)")
        if i in SELF_INTRO:
            t["speakerAttributionVerified"] = True
        return True
    if i in MOVE:
        slug, why = MOVE[i]
        s, tp = dirmap[slug], tmpl[slug]
        if t.get("speakerSlug") != slug:
            t["speakerReassignedFrom"] = t.get("speakerReassignedFrom") or t["speakerName"]
        t.update(speakerSlug=slug, speakerName=s["name"], speakerRole=s["role"],
                 speakingCapacity=tp.get("speakingCapacity"), representingOrg=tp.get("representingOrg"),
                 attributionNote="Checked by reading the transcript: " + why)
        if t.get("speakerAttributionVerified") is False and slug != UNID:
            t.pop("speakerAttributionVerified")
        return True
    return False


changed = sum(relabel(t) for t in turns)
byid = {t["id"]: t for t in turns}

# ---------- recompute directory stats for every affected speaker ----------
TOPIC_LABEL = {}
for s in directory:
    for ta in (s.get("analytics") or {}).get("topicAnalytics") or []:
        TOPIC_LABEL[ta["topic"]] = ta["label"]


def fmt(sec):
    sec = int(round(sec))
    if sec >= 3600:
        return f"{sec // 3600}h {sec % 3600 // 60:02d}m"
    return f"{sec // 60}m {sec % 60:02d}s" if sec >= 60 else f"{sec}s"


affected = {"richard-johnson", "john-johnson", ORR, COLLINS, CLERK, UNID} | {m[0] for m in MOVE.values()}
by = defaultdict(list)
for t in turns:
    by[t["speakerSlug"]].append(t)

for slug in affected:
    s = dirmap.get(slug)
    ts = by.get(slug, [])
    if s is None:
        continue
    if not ts:
        directory.remove(s)
        continue
    known = [float(t["durationSec"]) for t in ts if t.get("videoTiming") != "removed" and t.get("durationSec")]
    avg = round(sum(known) / len(known), 1) if known else 0.0
    emo = Counter(t.get("emotion") for t in ts if t.get("emotion"))
    themes = Counter(th for t in ts for th in (t.get("themes") or []))
    ords = sorted({(o["slug"] if isinstance(o, dict) else o) for t in ts for o in (t.get("ordinances") or [])})
    dates = sorted(t["date"] for t in ts if t.get("date"))
    s.update(turnCount=len(ts), meetingCount=len({t["meetingSlug"] for t in ts}), totalDurationSec=int(round(sum(known))),
             firstDate=dates[0], lastDate=dates[-1], topThemes=[k for k, _ in themes.most_common(4)],
             dominantEmotion=emo.most_common(1)[0][0] if emo else s.get("dominantEmotion"), emotions=dict(emo),
             maxImpactScore=max((t.get("impactScore") or 0) for t in ts), ordinanceCount=len(ords), ordinanceSlugs=ords)
    if slug == "richard-johnson":
        s["role"] = RJ_ROLE
    a = s.setdefault("analytics", {})
    caps = Counter(t.get("speakingCapacity") for t in ts)
    orgs = defaultdict(set)
    for t in ts:
        if t.get("representingOrg"):
            orgs[t.get("speakingCapacity")].add(t["representingOrg"])
    stance = Counter(t.get("stance") for t in ts if t.get("stance"))
    poo = [t["id"] for t in ts if t.get("hasPointOfOrder") or t.get("pointOfOrderType")]
    topic_rows = []
    for th, n in themes.most_common():
        sup = sum(1 for t in ts if th in (t.get("themes") or []) and t.get("stance") == "support_lobby_for")
        opp = sum(1 for t in ts if th in (t.get("themes") or []) and t.get("stance") == "oppose_challenge")
        topic_rows.append({"topic": th, "label": TOPIC_LABEL.get(th, th), "count": n, "pct": round(100 * n / len(ts), 1),
                           "supportCount": sup, "opposeCount": opp})
    a.update(historicalClipCount=len(ts), historicalMeetingCount=s["meetingCount"], avgSpeakingSec=avg,
             avgSpeakingFormatted=fmt(avg) if known else "n/a", totalSpeakingSec=round(sum(known), 1),
             totalSpeakingFormatted=fmt(sum(known)), maxSpeakingSec=round(max(known), 1) if known else 0.0,
             verifiedVideoClipCount=sum(1 for t in ts if t.get("videoTiming") != "removed"),
             pointOfOrderCount=len(poo), pointOfOrderTurnIds=poo, primaryCapacity=caps.most_common(1)[0][0],
             capacitiesBreakdown=[{"capacity": c, "count": n, "pct": round(100 * n / len(ts), 1), "orgs": sorted(orgs[c])}
                                  for c, n in caps.most_common()],
             stanceCounts=dict(stance), topicAnalytics=topic_rows)
    if slug == "richard-johnson":
        a["lobbiesFor"] = [f"{r['label']} (spoke for {r['supportCount']} time{'s' if r['supportCount'] != 1 else ''})" for r in sorted(topic_rows, key=lambda r: -r["supportCount"]) if r["supportCount"]][:3]
        a["opposes"] = [f"{r['label']} (spoke against {r['opposeCount']} time{'s' if r['opposeCount'] != 1 else ''})" for r in sorted(topic_rows, key=lambda r: -r["opposeCount"]) if r["opposeCount"]][:3]
        o = a.setdefault("osint", {})
        o.update(entityType="Former elected official", headline=f"{RJ_ROLE} • {len(ts)} clips in meeting videos ({dates[0][:4]}–{dates[-1][:4]})",
                 affiliations=["City of Cheyenne (Council Member, Ward III, 2015–2019 & 2021–2025)", "Cheyenne City Council President (2023)"])
    # per-clip summary copy used by the speaker cards
    summ = {"historicalClipCount": len(ts), "historicalMeetingCount": s["meetingCount"], "avgSpeakingSec": avg,
            "avgSpeakingFormatted": a["avgSpeakingFormatted"], "verifiedVideoClipCount": a["verifiedVideoClipCount"],
            "pointOfOrderCount": len(poo), "primaryCapacity": a["primaryCapacity"],
            "capacitiesSummary": [f"{c['capacity']} ({c['pct']}%)" for c in a["capacitiesBreakdown"]],
            "topTopics": [f"{r['label']} ({r['count']})" for r in topic_rows[:3]]}
    if slug == "richard-johnson":
        summ.update(lobbiesFor=a["lobbiesFor"], opposes=a["opposes"])
    for t in ts:
        sa = t.get("speakerAnalytics")
        if sa is None:
            base = next((x.get("speakerAnalytics") for x in ts if x.get("speakerAnalytics") and x["id"] not in MOVE), None)
            sa = t["speakerAnalytics"] = json.loads(json.dumps(base)) if base else {}
        elif t["id"] in MOVE:  # reassigned: take the new speaker's profile text
            base = next((x.get("speakerAnalytics") for x in ts if x.get("speakerAnalytics") and x["id"] not in MOVE and x["id"] not in KEEP), None)
            sa.clear()
            if base:
                sa.update(json.loads(json.dumps(base)))
        sa.update(summ)

(D / "speaker_turns.json").write_text(json.dumps(turns, separators=(",", ":")))
(D / "speakers_directory.json").write_text(json.dumps(directory, separators=(",", ":")))

# ---------- season shards carry their own copy of each clip ----------
nshard = 0
for f in sorted((D / "seasons").glob("*.json")):
    shard = json.loads(f.read_text())
    hit = False
    for m in shard.values():
        for i, t in enumerate(m.get("turns") or []):
            if t.get("id") in byid and (t["id"] in KEEP or t["id"] in MOVE):
                src = byid[t["id"]]
                for k in ("speakerSlug", "speakerName", "speakerRole", "speakingCapacity", "representingOrg", "attributionNote",
                          "speakerReassignedFrom", "speakerAnalytics"):
                    if k in src:
                        t[k] = src[k]
                if "speakerAttributionVerified" in src:
                    t["speakerAttributionVerified"] = src["speakerAttributionVerified"]
                else:
                    t.pop("speakerAttributionVerified", None)
                hit = True; nshard += 1
    if hit:
        f.write_text(json.dumps(shard, separators=(",", ":")))

# ---------- Who's Who ----------
ents = json.loads((D / "osint_entities.json").read_text())
for e in ents:
    if e["slug"] == "person-john-johnson" and "john-johnson" in dirmap:
        s = dirmap["john-johnson"]
        e.update(category="Business Groups", subtype=JJ_ROLE, keyPeople=["1734 Partners, LLC (principal)", "Capital City Hospitality, LLC"],
                 meetingCount=s["meetingCount"],
                 nexusSummary=("Principal of 1734 Partners, which opened Old Chicago in Cheyenne in 2006, and of Capital City Hospitality, "
                               "which bought the old Big Lots building at 3501 E. Lincolnway for Wyoming Discount Liquor. He came before the "
                               "city for liquor-license transfers in 2024 and 2026. (Two clips once listed under his name were really the "
                               "mayor and a committee chair opening meetings; they have been corrected.)"))
        for ls in e.get("linkedSpeakers") or []:
            if ls.get("slug") == "john-johnson":
                ls.update(role=JJ_ROLE, clipCount=s["turnCount"], sharedAppearances=s["meetingCount"])
    if e["slug"] == "person-richard-johnson":
        s = dirmap["richard-johnson"]
        e.update(subtype=RJ_ROLE, keyPeople=["City of Cheyenne (Council Member, Ward III, 2015–2019 & 2021–2025)", "Council President (2023)"],
                 meetingCount=s["meetingCount"],
                 nexusSummary=(f"Lifelong Cheyenne resident. Ward III council member 2015–2019 and 2021–2025 (lost re-election in "
                               f"November 2024); council president in 2023. Earlier the site credited him with 111 clips because automatic "
                               f"voice grouping lumped in the mayor, the clerk and others; after reading every transcript, {s['turnCount']} "
                               f"clips from {s['meetingCount']} meetings are really him, including two where he speaks as a resident."))
        e["verifiedProfiles"] = [p for p in e.get("verifiedProfiles", []) if "ballotpedia" not in p.get("url", "")] + [
            {"platform": "Ballotpedia", "label": "Richard Johnson (Wyoming) — election record", "url": "https://ballotpedia.org/Richard_Johnson_(Wyoming)"}]
        for ls in e.get("linkedSpeakers") or []:
            if ls.get("slug") == "richard-johnson":
                ls.update(role=RJ_ROLE, clipCount=s["turnCount"], sharedAppearances=s["meetingCount"])
    for ls in e.get("linkedSpeakers") or []:
        if ls.get("slug") in dirmap and ls.get("slug") != "richard-johnson":
            ls["clipCount"] = dirmap[ls["slug"]]["turnCount"]
(D / "osint_entities.json").write_text(json.dumps(ents, separators=(",", ":")))

print(f"relabelled {changed} clips ({len(KEEP)} kept with Johnson, {len(MOVE)} moved); shard copies {nshard}")
for slug in sorted(affected):
    s = dirmap.get(slug)
    print(f"  {slug:24s} {'removed' if s not in directory else s['turnCount']}")
