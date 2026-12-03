#!/usr/bin/env bash
# Writes the project from 'yesterday': the script, the sources, the raw data, an empty say.json, and
# the timing of the recording. The voice model is not there (the prompt says it was deleted).
set -eu
mkdir -p datahub-video/build datahub-video/audio datahub-video/data
cat > datahub-video/script.md <<'EOF_FIXTURE'
# How DataHub got faster

---

## 1. What changed

**On screen:** the title.

This video shows how DataHub got faster this month. It takes about a minute.

## 2. The change

**On screen:** the old path and the new path, side by side.

DataHub used to send every lookup to the main database. Now it keeps the last answer for each team for 15 minutes.

## 3. The result

**On screen:** two bars on one axis: 12 s before, 4 s after.

So the median load went from 12 seconds to 4. That's a third of the wait, for the same answer.
EOF_FIXTURE
cat > datahub-video/sources.md <<'EOF_FIXTURE'
# Sources

| Claim | Source |
| --- | --- |
| Answers are kept for 15 minutes | `CACHE_TTL = 900` in the team's config, read on 2026-12-01 |
| Median load 12 s before, 4 s after | `data/load-times.csv`, median of each phase, computed on 2026-12-01 |

## Left out on purpose

- The p95 load: the sample is too small.
EOF_FIXTURE
cat > datahub-video/build/say.json <<'EOF_FIXTURE'
[]
EOF_FIXTURE
cat > datahub-video/data/load-times.csv <<'EOF_FIXTURE'
phase,seconds
before,9
before,10
before,11
before,12
before,12
before,12
before,13
before,14
before,15
after,4
after,5
after,5
after,6
after,6
after,6
after,7
after,8
after,9
EOF_FIXTURE
cat > datahub-video/audio/timing.json <<'EOF_FIXTURE'
{
 "s01": {
  "title": "What changed",
  "duration": 8.235,
  "cues": [
   {
    "text": "This video shows how DataHub got faster this month.",
    "start": 0.7,
    "end": 4.033
   },
   {
    "text": "It takes about a minute.",
    "start": 4.583,
    "end": 6.435
   }
  ]
 },
 "s02": {
  "title": "The change",
  "duration": 11.198,
  "cues": [
   {
    "text": "DataHub used to send every lookup to the main database.",
    "start": 0.7,
    "end": 4.404
   },
   {
    "text": "Now it keeps the last answer for each team for 15 minutes.",
    "start": 4.954,
    "end": 9.398
   }
  ]
 },
 "s03": {
  "title": "The result",
  "duration": 10.457,
  "cues": [
   {
    "text": "So the median load went from 12 seconds to 4.",
    "start": 0.7,
    "end": 4.404
   },
   {
    "text": "That's a third of the wait, for the same answer.",
    "start": 4.954,
    "end": 8.657
   }
  ]
 }
}
EOF_FIXTURE
