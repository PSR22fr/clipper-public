The strongest fit for a Minecraft gameplay clipping channel is kiy0ni/auto-video-editor: it is built specifically for streams/gameplay, detects hype moments from audio and motion, has a Minecraft vocabulary pack, supports a facecam-over-gameplay vertical layout, and needs no LLM or GPU. Most “Opus Clip alternatives” are optimized for speech-first podcasts and will misjudge silent Minecraft action.
github

Top 8 repos
Rank	Repo	Stars	Last commit / activity	License	LLM / transcription needed	Fully free + local on Windows, 8 GB RAM, no GPU?
1	
kiy0ni/auto-video-editor
	14	Active; 14 commits, recent 2025–26 project	MIT	No LLM. Optional faster-whisper/OpenAI Whisper; can run without transcription	Yes — CPU-friendly; use base or small Whisper; hardware encoding optional. 
github

2	
Anil-matcha/AI-Youtube-Shorts-Generator
	6.7k	Sep 23, 2025	MIT	Local faster-whisper; highlight ranking needs OpenAI or Gemini API in local mode	Mostly — transcription, download, crop, and rendering are local; the LLM call is remote unless you modify it for Ollama. 
github

3	
modelscope/FunClip
	6.7k	Active through Sep 2026; v2.2.x releases	MIT code; separate model licenses	FunASR/Paraformer local ASR; LLM optional via OpenRouter/other gateways	Yes — local Gradio UI and CPU transcription; LLM is optional. 
github

4	
ClipsAI/clipsai
	807	Older/low-activity project; 68 commits	Check repo LICENSE	WhisperX transcription; Hugging Face token for Pyannote speaker diarization; no LLM required	Mostly — CPU feasible, but it is a library rather than a polished clipper; no burned captions or gameplay-aware selection. 
github

5	
JeremySNR/cutawan
	108	Active; 220 commits	MIT	Local faster-whisper for captions; clip finding needs ChatGPT/Codex, OpenRouter, or an OpenAI-compatible API	Partly — a Windows desktop installer and local captioning work without a GPU; automatic viral-clip finding needs an AI connection. 
github

6	
fiaful/openshorts
	0	Very active; 811 commits	MIT core; commercial license for cloud/	faster-whisper/Parakeet; Gemini by default, replaceable with Ollama/LM Studio/vLLM	Possible but tight — docs specify Docker and 8 GB+ RAM; local LLM works, but visual layout/silent-video features still want Gemini. 
github

7	
rayenboussayed/autoclip
	5	Active; 167 commits	Check repo LICENSE	faster-whisper local; optional local Ollama for re-ranking, titles, captions	Yes — explicitly adapts to RAM/CPU, chooses small Whisper on constrained machines, and works without an LLM. 
github

8	
Gutsken/Autoclip
	5	Active; 19 commits	MIT	Whisper + Ollama for fully offline operation, or an API key	Yes, with care — CPU works, but a 7B–8B Ollama model plus Whisper may be tight on 8 GB total RAM; use a smaller local model. 
github

Honorable mention: 
kakha13/youtube-shorts-generator
 — only 1 star, but its code is unusually clean and forkable: faster-whisper, OpenCV face-centered 9:16 crop, ASS word-by-word captions, and a editable four-axis highlight rubric. It is speech-only, however, so it is unsuitable as the primary engine for gameplay.
github

Why auto-video-editor wins for Minecraft

Gameplay-native moment detection: It scores loudness spikes, shouting, speech rate, exclamations, laughter, and custom “hype phrases” such as “clip that” or “let’s go,” rather than relying only on a transcript.
github

Minecraft-specific vocabulary: It includes a built-in Minecraft vocabulary pack and lets you add server names, friends’ nicknames, and community in-jokes, improving Whisper transcription and captions.
github

Correct vertical layout for streams: Its split layout puts the facecam above gameplay, while smart follows a detected face; it can also blur-fill a 16:9 frame into 9:16.
github

No cloud dependency for the core pipeline: FFmpeg plus Whisper handles transcription; the app can make highlight reels and captioned shorts without an LLM key.
github

Practical editing workflow: It exports Premiere/Resolve-compatible XML, EDL, SRT files, thumbnails, titles, chapters, and an editable project.json, so you can correct bad cuts rather than regenerate everything.
github

Best setup on your PC

Use auto-video-editor as the main pipeline:

text
Minecraft VOD / OBS recording
  -> auto-video-editor
  -> review candidate moments
  -> render 9:16 shorts with facecam split + burned captions
  -> manually promote the best 1-3 clips

For an 8 GB RAM, no-GPU Windows machine, start with:

Whisper model: base for speed, small if transcription accuracy matters.

Shorts layout: split if you use a webcam overlay; blur if you do not.

Clip length: 20–45 seconds for gameplay; use the hook option to open on the peak reaction.

Custom hype phrases: add Minecraft-specific triggers such as “clutch,” “one heart,” “raid,” “wither,” “hardcore,” “speedrun,” and your community’s catchphrases.

Keep the review step enabled: automated gameplay highlight detection is useful, but a human pass prevents bland mining/farming clips from becoming Shorts.
github

Important caveat

“Fully local” does not always mean “fully automatic.” AI-Youtube-Shorts-Generator, Cutawan, OpenShorts, and Gutsken/Autoclip generally use an LLM to choose highlights; on your machine, that means either an API key or a local Ollama model. For a Minecraft channel, I would avoid making an LLM the bottleneck: auto-video-editor’s audio/motion/hype scoring plus manual review will likely produce better gameplay clips than transcript-only virality ranking.
github
+1
