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
