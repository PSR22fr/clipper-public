# Minecraft clipping engine — plan (2026-12-09)
Research by px/gem/ds in research\ (Claude only read results).

Engine: kiy0ni/auto-video-editor (MIT, cloned in engine\). No LLM needed: scores loudness spikes,
shouting, laughter and hype phrases; Minecraft vocab pack; split layout (facecam top / gameplay bottom);
faster-whisper captions on CPU; project.json for manual review. Not installed yet (needs user OK).

Add-ons to build (ds-pipeline.md): chat-replay spikes (chat-downloader), Groq Whisper on candidate
windows only, score = 0.40 chatZ + 0.30 loudnessLU + 0.20 keywords + 0.10 speech density,
8-45 s clips, top 10-30/day, threshold 0.35 (floor 0.25). LLM (gem/ds) only for titles, batched.
Backups: Anil-matcha/AI-Youtube-Shorts-Generator (6.7k stars), modelscope/FunClip.

Goal: own Minecraft clipping channel. Clip campaigns are dropped (user, 2026-12-09).

## Architecture (user decision, 2026-12-09)
Render on GitHub Actions. The PC (or a cloud job) downloads and picks moments (cut list JSON);
a GitHub Actions job does the cutting + 9:16 rendering + captions for all clips, uploads them as an
artifact, and the PC downloads the finished clips. Same pattern as reel-studio.
When starting the clipper build in a new session, say "render on GitHub Actions" up front.

## Context pass (user asked, 2026-12-09): watch the whole video first
Before clipping, get the full video's auto-captions (yt-dlp --write-auto-subs json3, works on PC), make a
30 s block transcript, and send it to DeepSeek via tools_ask.py (Gemini errored on 56k chars).
DeepSeek returns story, chapters, 12 ranked clip candidates with hook titles and a 2-second context line each.
Those timestamps drive the cuts, and the hook + context line go on screen. Example: context\ds-context.md.
