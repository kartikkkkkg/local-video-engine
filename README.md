# Local Video Engine

A fully local, approve-once video factory for short animated reels. Runs on a Mac Mini (M5 Pro 64GB) with local models only — no cloud generation, no API keys, no per-video fees.

**Approve one video once → the engine creates hundreds.** The approval locks a template hash (characters + voice + style + captions + moves); the batch queue refuses to run if the config drifts from what was approved.

## How it works

```
Story bank (160 stories) → Ollama qwen3:32b writes scene scripts
→ ComfyUI FLUX.2 Klein keyframes locked to the character reference
→ Tier R rig animation (articulated characters, lip-sync, gestures)
→ Local voice (Chatterbox clone / Kokoro presets)
→ QC gate (resolution, duration, audio, face consistency)
→ output/<id>.mp4 + manifest per video
```

- **Tier R rig animation is the batch standard** (locked 2026-12-04): fully animated characters — arms gesture, heads tilt, eyes blink, mouths lip-sync — at ~2–4 minutes and ~2 paise of electricity per reel (estimates until benchmarked on the target machine). Tier H (Wan 2.2 hero shots + rig) and Tier W (full Wan) remain per-video upgrades.
- **Two lanes, one engine:** Kahani (100 Hindi question-hook stories, Din numbering) and persona comedy (60 hooks, one locked duo).
- **Your voice, your characters:** everything lives in `config.json` and `characters/`. Clone a voice from a 5–10s clip, or pick a preset; drop in character sheets, or describe characters and build a Character Bible.

## Quick test (5 minutes, no models needed)

```sh
git clone https://github.com/kartikkkkkg/local-video-engine.git ~/video-engine
cd ~/video-engine
brew install python@3.12 ffmpeg uv
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt
time python3 make_reel.py --story K001 --bank stories/proof_k001.json --voice-file voice-auditions/K001-full-narration-V1.mp3
open output/K001.mp4
python3 queue.py run --batch 1        # must refuse: no approval yet
python3 queue.py approve --story K001 # locks the template
python3 queue.py status
```

Full guide: [TEST-ON-MAC.md](TEST-ON-MAC.md) · System design: [SYSTEM.md](SYSTEM.md) · Model setup + benchmarks: [V0-mac-setup-runbook.md](V0-mac-setup-runbook.md) · Contexts: [Video-Context-Atlas.md](Video-Context-Atlas.md)

## Full local setup (V0)

Ollama (`qwen3:32b`) for scripts, ComfyUI (MPS) with Wan 2.2 + FLUX.2 Klein 4B for keyframes/motion upgrades, Kokoro/Chatterbox for voices. Mac rule: GGUF or BF16 weights only — FP8 fails on MPS. Validate the ComfyUI workflow templates against `/object_info` before first render (`workflows/README.md`).

## Cost

Software and models: ₹0 (Apache 2.0 / MIT licences, monetisation-safe). Electricity only: ~2 paise per Tier R reel, ~₹2 per 100-reel batch at ₹8/kWh and ~50W render load.

## Layout

- `config.json` — every owner choice (characters, voice, lane, tiers)
- `engine.py` — brain / voice / keyframes / rig motion / QC pipeline
- `make_reel.py` — make one reel (the approval prototype)
- `queue.py` — approve-once gate + resumable batch queue
- `stories/` — 100 Kahani + 60 comedy story bank
- `workflows/` — ComfyUI API templates (Wan 2.2 I2V, FLUX.2 Klein keyframes)
- `characters/` — character sheets; production rigs load part sheets from `characters/rig_parts/`
- `voice-auditions/` — voice samples to pick from
