#!/usr/bin/env python3
"""
Extract YouTube video title, transcript, and description.
Usage: python extract_transcript.py <youtube_url> [--languages en,en-US,he]
  Or set YOUTUBE_URL env var (CLI arg takes precedence).
  Language order: --languages flag > TRANSCRIPT_LANGUAGES env var > default (en,en-US)
Outputs JSON to stdout:
  {title, content, transcript, description, source_type}
  source_type: "transcript+description" | "transcript" | "description"
"""

import argparse
import json
import os
import re
import sys

YOUTUBE_RE = re.compile(r"^https?://(www\.)?(youtube\.com|youtu\.be)/")
DEFAULT_LANGUAGES = ["en", "en-US"]


def extract_video_id(url: str) -> str:
    m = re.search(r"(?:v=|/|youtu\.be/)([0-9A-Za-z_-]{11})", url)
    if m:
        return m.group(1)
    raise ValueError(f"Cannot extract video ID from: {url}")


def get_content(url: str, languages: list = None) -> dict:
    if languages is None:
        languages = DEFAULT_LANGUAGES
    video_id = extract_video_id(url)
    title = url  # fallback
    description = ""

    # Get title + description via yt-dlp
    try:
        import yt_dlp
        opts = {"quiet": True, "no_warnings": True, "skip_download": True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info_data = ydl.extract_info(url, download=False)
        title = info_data.get("title", url)
        description = info_data.get("description", "")
    except Exception as e:
        print("[warn] yt-dlp failed to fetch video info", file=sys.stderr)
        print(f"[debug] {e}", file=sys.stderr)

    # Try transcript with youtube_transcript_api v1.2+ API
    transcript_text = ""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled

        ytt_api = YouTubeTranscriptApi()

        try:
            entries = ytt_api.fetch(video_id, languages=languages).to_raw_data()
        except (NoTranscriptFound, TranscriptsDisabled):
            transcripts = ytt_api.list(video_id)
            entries = transcripts.find_generated_transcript(languages).fetch().to_raw_data()

        transcript_text = " ".join(e["text"] for e in entries)

    except Exception as e:
        print(f"[warn] Transcript unavailable ({type(e).__name__})", file=sys.stderr)

    # Build combined content and determine source_type
    if transcript_text and description:
        source_type = "transcript+description"
        content = f"Title: {title}\n\nTranscript:\n{transcript_text}\n\nDescription:\n{description}"
    elif transcript_text:
        source_type = "transcript"
        content = f"Title: {title}\n\nTranscript:\n{transcript_text}"
    elif description:
        source_type = "description"
        content = f"Title: {title}\n\nDescription:\n{description}"
    else:
        return {
            "error": "No transcript or description available. Try a video with captions or a detailed description.",
            "title": title,
        }

    return {
        "title": title,
        "content": content,
        "transcript": transcript_text,
        "description": description,
        "source_type": source_type,
    }


def main():
    parser = argparse.ArgumentParser(description="Extract YouTube video content")
    parser.add_argument("url", nargs="?", default=None, help="YouTube URL (or set YOUTUBE_URL env var)")
    parser.add_argument("--languages", default=None,
                        help="Comma-separated language codes for transcript (e.g., en,en-US,he). "
                             "Falls back to TRANSCRIPT_LANGUAGES env var, then defaults to en,en-US.")
    args = parser.parse_args()

    url = args.url or os.getenv("YOUTUBE_URL", "").strip()
    if not url:
        print(json.dumps({"error": "Provide a YouTube URL as CLI arg or set YOUTUBE_URL env var"}))
        sys.exit(1)

    if not YOUTUBE_RE.match(url):
        print(json.dumps({"error": "URL must be a YouTube link (youtube.com or youtu.be)"}))
        sys.exit(1)

    if args.languages:
        languages = [l.strip() for l in args.languages.split(",") if l.strip()]
    elif os.getenv("TRANSCRIPT_LANGUAGES"):
        languages = [l.strip() for l in os.getenv("TRANSCRIPT_LANGUAGES").split(",") if l.strip()]
    else:
        languages = DEFAULT_LANGUAGES

    result = get_content(url, languages)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
