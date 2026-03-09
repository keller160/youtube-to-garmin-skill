# youtube-to-garmin

A [Claude Code](https://claude.ai/code) skill that converts YouTube workout videos into structured Garmin Connect workouts and uploads them directly to your account.

## What it does

Paste a YouTube workout video URL into Claude Code and get a fully structured Garmin Connect workout uploaded to your account — ready to sync to your watch. The skill extracts the video transcript and description, analyzes the exercise structure, lets you review and adjust, then uploads.

**Supports:** HIIT, Tabata, circuit training, interval workouts, and any video with a transcript or structured description.

## Prerequisites

Python 3.8+ and the following packages:

```bash
pip install yt-dlp youtube-transcript-api garminconnect "pydantic>=2.0" garth
```

## Installation

Copy the skill to your Claude Code skills directory:

```bash
# macOS / Linux
cp -r youtube-to-garmin-skill ~/.claude/skills/youtube-to-garmin

# Windows (PowerShell)
Copy-Item -Recurse youtube-to-garmin-skill $env:USERPROFILE\.claude\skills\youtube-to-garmin
```

Or if you have Claude Code's skill installer:

```bash
claude skill install youtube-to-garmin-skill/
```

## Usage

In Claude Code, just mention a YouTube workout URL and Garmin in the same message:

```
/youtube-to-garmin https://www.youtube.com/watch?v=...
```

Or naturally:

> "Upload this YouTube HIIT workout to Garmin: https://youtube.com/..."

> "Turn this Tabata video into a Garmin workout: https://youtu.be/..."

Claude will:
1. Extract the video transcript and description
2. Build a structured workout (rounds, intervals, rest periods)
3. Show you a summary table to review and adjust
4. Upload to Garmin Connect on your confirmation

## Garmin Credentials Setup

Set your credentials as environment variables before first use:

```bash
# macOS / Linux
export GARMIN_EMAIL="your@email.com"
export GARMIN_PASSWORD="yourpassword"

# Windows (PowerShell)
$env:GARMIN_EMAIL="your@email.com"
$env:GARMIN_PASSWORD="yourpassword"
```

Tokens are saved to `~/.garmin_tokens` after the first login — no credentials needed on subsequent runs. Expired tokens are detected and refreshed automatically.

## Language Configuration

By default, transcripts are fetched in English (`en`, `en-US`). To prefer other languages:

```bash
# CLI flag (when running extract_transcript.py directly)
python scripts/extract_transcript.py <url> --languages he,iw,en,en-US

# Environment variable
export TRANSCRIPT_LANGUAGES="he,iw,en,en-US"
```

Priority: `--languages` flag > `TRANSCRIPT_LANGUAGES` env var > default (`en,en-US`).

## Scripts

The scripts in `scripts/` can also be used standalone:

```bash
# Extract transcript/description to JSON
python scripts/extract_transcript.py https://www.youtube.com/watch?v=...

# Upload a workout JSON file
python scripts/upload_workout.py workout.json
```

On Windows, prefix with `PYTHONIOENCODING=utf-8` to avoid encoding errors.

## Gotchas

| Issue | Fix |
|-------|-----|
| Windows `UnicodeEncodeError` | Prefix commands with `PYTHONIOENCODING=utf-8` |
| `garminconnect` login 401 | Script auto-falls back to `garth` direct login |
| pydantic v1 installed | `pip install "pydantic>=2.0"` |
| Garmin step limit (~50) | Keep total steps under 50; merge short exercises or reduce rounds |
| No transcript available | Script falls back to video description; try a video with captions |

## License

MIT — see [LICENSE](LICENSE).
