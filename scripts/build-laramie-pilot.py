#!/usr/bin/env python3
"""Reproduce the one-meeting Laramie pilot from a pinned official PDF; never invent clips.
Requires pypdf. This script does not fetch or publish anything.
"""
import hashlib
import json
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "cities/laramie/sources/2026-02-03-council-minutes.pdf"
EXPECTED = "f7c6418b3ab7d42c752d22fd50ce7a6dcc3b0baecb79d269cd3c3d948e678eae"
URL = "https://www.cityoflaramie.org/AgendaCenter/ViewFile/Minutes/_02032026-3793"
raw = SOURCE.read_bytes()
if hashlib.sha256(raw).hexdigest() != EXPECTED:
    raise SystemExit("Official source hash changed; review it before rebuilding the pilot.")
reader = PdfReader(SOURCE)
text = "\n\n".join(f"[PDF page {i + 1}]\n{p.extract_text()}" for i, p in enumerate(reader.pages[:5]))
OUT = ROOT / "cities/laramie/data"
OUT.mkdir(parents=True, exist_ok=True)
def write(name, value):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")

slug = "2026-02-03-council"
names = ["William Bowling", "Jim Fried", "Brandon Newman", "Erin O'Doherty", "Joe Shumway", "Melanie Vigil", "Micah Richardson", "Sharon Cumbie", "Matt Lockhart"]
surnames = ["Bowling", "Fried", "Newman", "O'Doherty", "Shumway", "Vigil", "Richardson", "Cumbie", "Lockhart"]
speakers = [{"slug": name.lower().replace("'", "").replace(" ", "-"), "name": name, "lastName": last, "role": "Mayor" if last == "Cumbie" else "Council Member", "canVote": True,
             "turnCount": 0, "meetingCount": 0, "totalDurationSec": 0, "topThemes": [], "analytics": {}} for name, last in zip(names, surnames)]
roll = "Roll call showed Aye: Bowling, Fried, Newman, O'Doherty, Shumway, Vigil, Richardson, and Cumbie. Nay: None. Absent: Lockhart. MOTION CARRIED."
amendment_roll = "Roll call on the amendment showed Aye: Bowling, Fried, Newman, O'Doherty, Shumway, Vigil, Richardson, and Cumbie. Nay: None. Absent: Lockhart. MOTION CARRIED."
main_roll = "Roll call on the main motion showed Aye: Bowling, Fried, Newman, O'Doherty, Shumway, Vigil, Richardson, and Cumbie. Nay: None. Absent: Lockhart. MOTION CARRIED."
# Curated source excerpts, with whitespace normalized. Human verification is deliberately NOT asserted.
votes = []
def vote(item, page, excerpt, named=True):
    votes.append({"meeting": slug, "idx": len(votes), "itemNo": item, "excerpt": excerpt, "result": "carried", "unanimous": False,
                  "yesNames": surnames[:8] if named else [], "noNames": [], "absentNames": ["Lockhart"] if named else [], "source": "official minutes",
                  "sourceUrl": URL, "sourcePage": page, "rollCallVerified": False, "extractionMethod": "Curated from official PDF text; pending human review"})
vote("5.D", 2, "MOTION BY RICHARDSON, seconded by Vigil, that the Agenda be set as submitted. MOTION CARRIED by voice vote.", False)
vote("8", 2, "MOTION BY RICHARDSON, seconded by Shumway, that the Consent Agenda be approved and that each specific action on the Consent Agenda be approved as indicated. " + roll)
vote("11", 4, "MOTION BY RICHARDSON, seconded by Newman, to award the bid for the 2026 Street Rehabilitation Project to Knife River Corporation in the amount of eight million twenty-three thousand six hundred sixty-nine dollars ($8,023,669.00) plus a contingency of one million five hundred thousand dollars ($1,500,000.00), and authorize the Mayor and City Clerk to sign. " + roll)
vote("12-amendment", 4, "MOTION BY O'DOHERTY, seconded by Richardson, to amend section 13.80.070.A.2 to read \"The property is exempt under 13.80.020.D.\" " + amendment_roll)
vote("12-main", 4, "MOTION BY O'DOHERTY, seconded by Richardson, that the Laramie City Council approve Original Ordinance No. 2116, on third reading and final reading, amending Laramie Municipal Code Title 13, Division VII, Chapter 13.80, related to Surface Water Drainage, and authorize the Mayor and City Clerk to sign. " + main_roll)
vote("13", 5, "MOTION BY FRIED, seconded by Newman, that the City Council approve Resolution 2026-16, amending the appropriations for Fiscal Year 2025-2026 in the amount of five hundred thousand dollars ($500,000) to fund the needed replacement of the Ice & Event Center chiller and compressors, and authorize the Mayor and City Clerk to sign. " + roll)
vote("16", 5, "MOTION BY O'DOHERTY, seconded by Bowling, to adjourn. MOTION CARRIED by voice vote.", False)
items = [
    {"itemNo": "8", "title": "Approval of Consent Agenda", "kind": "consent", "sourcePage": 2},
    {"itemNo": "11", "title": "Bid Award for the 2026 Street Rehabilitation Project", "kind": "procurement", "amountUsd": 8023669, "sourcePage": 4},
    {"itemNo": "12", "title": "Original Ordinance No. 2116, Amending Laramie Municipal Code Title 13, Division VII, Chapter 13.80, Related to Surface Water Drainage", "kind": "ordinance", "reading": "third", "sourcePage": 4},
    {"itemNo": "13", "title": "Resolution 2026-16, Amending the Appropriations for Fiscal Year 2025-2026 for Replacement of the Ice and Event Center Chiller and Compressors", "kind": "resolution", "amountUsd": 500000, "sourcePage": 5},
]
episode = {"slug": slug, "date": "2026-02-03", "body": "council", "bodyName": "City Council", "season": 2026, "title": "Laramie City Council Regular Meeting — February 3, 2026",
           "logline": "Official minutes. This pilot indexes selected items and recorded motions only; no video or word-for-word speaker transcript has been ingested.", "phase": "archived", "featured": True,
           "tags": ["Official minutes", "Limited pilot"], "minutesUrl": URL, "agendaUrl": "", "videoUrl": "", "mp4Url": "", "itemCount": len(items), "docCount": 1, "turnCount": 0, "voteCount": len(votes)}
doc = {"id": 1, "role": "minutes", "title": "Laramie City Council regular meeting minutes — February 3, 2026", "url": URL, "pages": len(reader.pages), "ocr": False,
       "sha1": hashlib.sha1(raw).hexdigest(), "sha256": EXPECTED, "meetingSlug": slug, "date": episode["date"], "season": 2026, "bodyName": "City Council", "episodeTitle": episode["title"]}
write("city.json", {"id": "laramie", "name": "Laramie", "region": "Wyoming", "title": "Laramie Civic Records — Pilot", "status": "source-backed pilot",
                    "officialUrl": "https://www.cityoflaramie.org/", "editions": [{"title": "Cheyenne archive", "url": "../../"}], "coverageNote": "Limited pilot: one meeting (2026-02-03), one official minutes PDF, four selected items and seven recorded motions (five named roll calls). No video clips, full transcript, earlier ordinance readings, or complete-city coverage are claimed. Vote extractions await human review."})
write("episodes_index.json", [episode])
write("speaker_turns.json", [])
write("speakers_directory.json", speakers)
write("people.json", [{"name": s["name"], "role": s["role"], "meetings": [] if s["lastName"] == "Lockhart" else [slug]} for s in speakers])
write("ordinances.json", [{"slug": "ordinance-2116", "key": "2116", "title": items[2]["title"], "kind": "Code amendment", "sources": [URL], "firstDate": None, "lastDate": episode["date"],
                           "readings": [{"stage": "Third and final reading (only indexed reading)", "date": episode["date"], "body": "City Council", "meeting": slug, "context": "Source: official minutes, item 12, PDF page 4. Earlier readings have not been ingested."}]}])
write("documents_compact.json", [doc])
write("featured.json", {"slug": slug, "title": episode["title"], "logline": episode["logline"]})
write("seasons/2026.json", {slug: {"items": items, "votes": votes, "docs": [{**doc, "bodySnippet": text, "textPages": [1, 2, 3, 4, 5]}], "briefs": [], "turns": []}})
write("provenance_videos.json", {"summaryStats": {"totalFilesAudited": 1}, "masterFilms": [], "chapters": [], "sources": [{"title": doc["title"], "url": URL, "sha256": EXPECTED, "note": "Original PDF pinned locally. Minutes pages 1–5 only are extracted; expenditure appendix pages 6–11 is not indexed. No human verification is asserted."}]})
print("Built Laramie pilot: 1 source-backed meeting; 7 motions; 5 named roll calls; 0 invented clips.")
