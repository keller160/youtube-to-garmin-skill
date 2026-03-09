---
name: youtube-to-garmin
description: >
  Convert a YouTube workout video into a Garmin Connect workout and upload it to the user's account.
  Use this skill when the user mentions any of: YouTube workout, Garmin workout, HIIT to Garmin,
  upload workout to Garmin, create Garmin workout from video, send workout to watch,
  Vivo Active workout, Garmin Connect training, or any variation of "take this video and make a workout".
  Also trigger when user mentions "Tabata" or "HIIT" together with Garmin or a watch.
---

## Prerequisites

Install dependencies once:
```bash
pip install yt-dlp youtube-transcript-api garminconnect "pydantic>=2.0" garth
```

Scripts live at `${CLAUDE_SKILL_DIR}/scripts/`. Use them directly — do not re-create them.

---

## Step 1 — Extract video content

```bash
PYTHONIOENCODING=utf-8 python "${CLAUDE_SKILL_DIR}/scripts/extract_transcript.py" "<youtube_url>"
```

Output JSON fields:
- `title` — video title
- `transcript` — raw ASR transcript (may be noisy)
- `description` — video description (often has structured exercise lists)
- `content` — combined text for analysis
- `source_type` — `"transcript+description"` | `"transcript"` | `"description"`

---

## Step 2 — Analyze and build workout JSON

Parse **both** `description` and `transcript`. The description often has clean exercise names and timings; the transcript fills in cues and verbal structure. Prefer description for exercise names when both exist.

Build a workout JSON matching this schema:

```json
{
  "workout_name": "string (max 50 chars)",
  "warmup_seconds": 0,
  "cooldown_seconds": 0,
  "rounds": [
    {
      "repeat_count": 1,
      "rest_after_round_seconds": 0,
      "exercises": [
        {
          "name": "string",
          "work_seconds": 30,
          "rest_seconds": 10
        }
      ]
    }
  ]
}
```

Rules:
- Group repeated circuits into a single round with `repeat_count > 1`
- `rest_seconds` inside an exercise = rest immediately after that exercise
- `rest_after_round_seconds` = rest between full rounds
- Garmin supports ~50 steps total (each exercise + rest = 2 steps; repeat groups count as 1)

---

## Step 3 — Present for review

Show the user a summary table before uploading:

```
Workout: <name>
Warmup: <Xs>  Cooldown: <Xs>

Round 1 (x<N>):
  Exercise          Work    Rest
  ──────────────────────────────
  Exercise Name     30s     10s
  ...
Rest between rounds: <Xs>

Estimated duration: ~<M> min
Total steps: <N>
```

Ask the user to confirm or adjust before proceeding.

---

## Step 4 — Upload to Garmin Connect

Save the workout JSON to a temp file, then upload:

```bash
# Save workout JSON
python -c "import json; open('/tmp/workout.json','w').write(json.dumps(<workout_dict>))"

# Upload
PYTHONIOENCODING=utf-8 python "${CLAUDE_SKILL_DIR}/scripts/upload_workout.py" /tmp/workout.json
```

On success, output is: `{"status": "success", "workoutId": <id>, "workoutName": "<name>"}`

Report the workout ID and name to the user. The workout will appear in Garmin Connect → Workouts.

---

## Authentication

**First time:** Set env vars before running upload:
```bash
export GARMIN_EMAIL="your@email.com"
export GARMIN_PASSWORD="yourpassword"
```
Tokens are saved to `~/.garmin_tokens` and reused on subsequent runs — no env vars needed after first login.

**Token expiry:** The script auto-detects expired tokens and re-authenticates using env vars.

---

## Gotchas

| Issue | Fix |
|-------|-----|
| Windows `UnicodeEncodeError` | Prefix commands with `PYTHONIOENCODING=utf-8` |
| `garminconnect` login 401 | Script auto-falls back to `garth` direct login |
| pydantic v1 installed | `pip install "pydantic>=2.0"` |
| Garmin step limit (~50) | Keep total steps under 50; merge short exercises or reduce rounds |
| Noisy ASR transcript | Cross-reference with description; prefer description for exercise names |
| No transcript or description | Script returns `{"error": "..."}` — try a different video |
| `source_type: "description"` only | Transcript was unavailable; analysis relies on description alone |
