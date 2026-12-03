# Ad Factory

Mass-produces 4:5 issue ads in The Real Windy City house style from the meeting archive.

**Open in Colab:** https://colab.research.google.com/github/therealwindycity/real-windy-city-tv/blob/adfactory/adfactory/RWC_Ad_Factory.ipynb

## Pipeline
1. **mine** (`rwcads/mine.py`) reads every meeting's auto-caption SRT (word-level timing) and finds quotable
   moments for 14 phrase families (time limits, points of order, data centers, water, annexation, taxes and rates,
   budget, transparency, legal, housing, roads, safety, growth). Each moment is cut at natural breaks (speaker change,
   pause, sentence end), scored for clarity, and stored with word-timed caption segments. Per-meeting phrase counts go to `stats.json`.
2. **plan** (`rwcads/plan.py`) turns moments and stats into ad specs across 10 templates. Specs vary in length (≈20 s to 2 min)
   and complexity (plain cards → animated counters, charts, split screens):

   | template | what it is |
   |---|---|
   | `montage` | title, optional animated counter, 2–6 clips on one topic, question, call to action |
   | `clock` | ticking 3:00 card plus a run of "your time is up" moments |
   | `yearchart` | animated per-meeting bar chart for a topic, then clips from the peak meetings |
   | `compare` | Cheyenne council vs. long U.S. council meetings (per 100), plus clips |
   | `recap` | one meeting: animated "what came up" chart, its best 2–4 clips |
   | `voice` | interest piece: residents "in their own words", ends with "what would you say?" |
   | `thennow` | split screen, early vs. late in the year, same topic |
   | `teaser` | about 20 s: one clip and one question |
   | `spotlight` | hand-verified, named moment (black-and-white official), freeze-frame pull quote, sourced fact |
   | `sagafull` | **ordinance storyline**: animated timeline of every stop (council and committee), then one chapter per reading (minutes on the item, phrases heard, postpone/amend talk) with the item being called and the best moments, an attention curve across readings, the motion as heard, record checks, question |
   | `sagacut` | the same storyline with one clip per reading (about 60–100 s) |
   | `sagatrailer` | timeline, the single strongest moment, record checks (about 45 s) |
   | `arc` | companion ordinances (for example an annexation and its zoning) in two lanes, moving stop by stop |
   | `quietvote` | one item decided with no public and no council comment heard, with a running clock from the item call |
   | `night` | one meeting's agenda as a ledger: time per item, the fastest decision, the clock on the public that night |
   | `samenight` | two speeds, one night: the quietest decision vs. the item the public spoke on (split screen) |
   | `investigation` | hand-verified features (`rwcads/investigations.py`): *67 Seconds*, *Thank You For Calling*, *Sick and Tired of Showing Up*, *Two Rooms* |
   | `exchange` | one verified exchange on the dais (point of order, "you're out of order", mayor vs. member) with what was on the table |
   | `dais_night` | every verified dais exchange from one meeting, in order |
   | `dais_type` | one kind of friction across the year: points of order, the chair vs. the council, colleague vs. colleague, the dais vs. the room |
   | `dais_year` | *Order in the Chamber*: the year by month, with head-to-head split screens |
   | `our_show` | *This Is Our Show*: one member's year-long argument with the chair over process |

   Dais friction: `rwcads/friction.py` searches every meeting's captions for contested-exchange language outside public-comment
   turns and writes `friction_candidates.json` for review. Only moments copied into `data/friction_verified.json`, after reading
   the transcript, are used (`rwcads/dais.py`).

   Storylines come from `rwcads/ordinances.py`. It merges the archive's reading list (`data/ordinances.json`, from agenda
   packets and captions), splits reused titles into separate reading cycles, and finds each reading inside that meeting's
   captions from the title's distinctive words (street names, section numbers). The search prefers the moment the item is
   called, and the span runs until the motion or the next item. Record checks (a stage listed twice, long gaps, no third reading,
   a third reading listed at a committee) are shown as questions, with "confirm with the City Clerk".
3. **render** (`rwcads/render.py`) builds each spec: Kokoro narration, word-by-word captions, black-and-white treatment for
   verified officials, drone and impact score varied per ad, and a QR end card. Clips are read straight from the GitHub
   release with ranged requests, so whole meeting videos are not downloaded.
4. **factory** (`rwcads/factory.py`) renders in parallel, skips finished ads, shards across sessions (`--shard i --of n`),
   and writes `manifest.csv` (post text plus every quote to review) and a `.json` spec beside each mp4.

## Accuracy rules built in
- Every clip is labelled *machine captions*. Spoken names after Mr./Ms./Dr. become `[Name]`, because caption names are unreliable.
- Officials are named only in `data/verified_moments.json` (identity checked on camera). Auto clips say "On the record".
- Every number on screen is an exact-phrase count from the caption index, with the source line on the card.
- National comparisons (`config.json › national`) apply only to City Council patterns measured against 9,059 long U.S. council meetings.
- `manifest.csv › review` lists each quote with meeting and timestamps. **Watch each ad before posting.**

## Speed
On free Colab (2 vCPU), expect about 2–4 minutes per ad. For hundreds of ads, open the notebook in several sessions with
`SHARD = 0, 1, 2…` and the same `OF`, use a high-CPU runtime, or set `encoder_preset = ultrafast` and `anim_fps = 15`.

## Local
```
export RWC_WORK=/path/to/work        # models/ must hold kokoro-v1.0.onnx and voices-v1.0.bin
python -m rwcads.mine && python -m rwcads.plan 300 7 && python -m rwcads.factory --out out --workers 4
```
