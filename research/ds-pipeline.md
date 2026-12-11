Ingest VOD/live stream and chat replay. Align chat timestamps to video time.

Detect chat spikes: bucket messages per 10s, flag buckets exceeding median (last 3–10 min) × 1.7 with minimum 10 messages; merge adjacent spikes; center candidate window on peak .-
7
-
13

Run ffmpeg loudness timeline on the whole VOD (ebur128, 5s windows). Flag jumps >6 LU between windows .-
2

Merge chat-spike and loudness-jump timestamps into candidate windows (pre-roll 15s, post-roll 30s). Drop overlaps .-
7

Extract audio only for candidate windows. Send to Groq Whisper (whisper-large-v3-turbo, verbose_json, word timestamps) .-
3

Score each candidate: Score = 0.40 × ChatSpikeZ + 0.30 × LoudnessJumpLU + 0.20 × KeywordHits + 0.10 × SpeechDensity. Weights sum to 1.00. ChatSpikeZ capped at 10; LoudnessJumpLU capped at 20; KeywordHits counts hype words (e.g., "no way", "insane", "clip that") per 10s; SpeechDensity = words/second.

Rank by Score. Keep top N where N = target daily clips (10–30). Enforce minimum score threshold 0.35 to avoid weak days.

Clip length rules: hard min 8s, hard max 45s. Snap cut boundaries to nearest sentence/word boundary from Whisper timestamps within ±3s. If no boundary found, use ±2s around spike peak.

Layout: 1080×1920 vertical. Top 40% = facecam crop (centered, scaled to width). Bottom 60% = gameplay crop (center-crop from 16:9 source). Thin divider line between. If no facecam detected in source region, gameplay fills 100% with blurred background .-
4

Caption style: burned-in ASS subtitles. 2–4 words per cue, uppercase, bold sans-serif, white fill with 4px black outline, positioned center-bottom of gameplay area. Highlight spoken word in yellow. No emojis unless keyword score >0.7.

Render with ffmpeg: trim, layout crop/stack, burn captions, loudnorm to −16 LUFS, H.264/AAC, 1080×1920.

Output 10–30 clips/day: run pipeline after each stream. If candidate count exceeds 30, take top 30 by score. If below 10, lower threshold to 0.25 and re-rank; never force-fill with sub-0.25 clips. Save metadata JSON per clip (score components, timestamps, transcript snippet).
