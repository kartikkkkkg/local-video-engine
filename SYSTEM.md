# Local Video Engine — System Guide

Kartik's system: **approve one video once → the Mac Mini creates hundreds**, fully local, with Kartik's chosen voice and characters. No cloud generation in production, no per-video approvals after the template is locked.

## How it works

```
Story bank (160 stories)          characters/ (Kartik's sheets)
        │                                   │
        ▼                                   ▼
  brain: Ollama qwen3:32b ──► scene script (hook, beats, answer, moves)
        │
        ▼
  keyframes: ComfyUI FLUX.2 Klein + character reference (identity lock)
        │
        ▼
  motion: Tier R code/rig renderer (daily volume)  ·  Wan 2.2 (hero shots)
        │
        ▼
  voice: Chatterbox clone / Kokoro presets (Kartik's locked local voice)
        │
        ▼
  QC gate: resolution, duration, audio, vision consistency vs character sheet
        │
        ▼
  output/<id>.mp4 + <id>.manifest.json  (every video fully traceable)
```

- **Approve once:** `queue.py approve` records a hash of the locked template (character pack + voice + style + captions + moves). Batch refuses to run if the config drifts from the approved hash. Changing voice or characters means a new prototype and a new approval — by design.
- **Hundreds:** `queue.py run --batch 100` walks the story bank, renders, QC-gates, retries failures once, and is resumable — stop it anytime, rerun, it continues where it left off. QC-rejected videos are listed with reasons, never silently published.
- **Your voice, your characters:** everything Kartik chooses lives in `config.json` and `characters/`. His own characters: drop character sheets in `characters/` and point `character_pack.sheet` at them. His voice: a 5–10 second reference clip in `voice/clone-reference.wav` for Chatterbox cloning, or a Kokoro preset id.

## The two lanes (one engine)

| | Kahani lane | Persona comedy lane |
|---|---|---|
| Bank | `stories/kahani_bank.json` — 100 stories | `stories/comedy_bank.json` — 60 hooks |
| Format | Hindi question hook → story → answer payoff, Din numbering | POV / podcast / daily-life gags |
| Characters | Per-story sheets in one locked storybook style + narrator host | One locked duo, every video |
| Why | Fastest to volume, infinite public-domain stories | Owned IP, brand + merch potential |

## Production tiers — all fully animated, never a slideshow

Kartik's standing rule (Bandook, 2026-11-10): real moving characters, never a Ken Burns photo slideshow. Every production tier animates the characters themselves; camera moves are added on top, never instead.

**Standard locked by Kartik on 2026-12-04: Tier R.** The batch standard is rig animation for fastest hundreds; Tier H/W stay available as per-video upgrades. At Tier R numbers, the full 160-story bank renders in roughly 8 hours for about ₹3 of electricity (estimates until V0 benchmarks), building a stockpile that publishes 3–5 reels a day for a month.

- **Tier R (rig):** characters are articulated rigs built from the approved character art — arms wave and gesture, heads tilt, eyes blink, legs step, mouths lip-sync to the voice waveform. Fully animated 2D, minutes per video. The hundreds lane. Engine implementation: `render_rig` in `engine.py` — Kahani layout = living story panel (parallax, glow, sparkles) + narrator rig overlay with per-beat gestures; production rigs load FLUX part sheets from `characters/rig_parts/<pack>/` (body/head/arms/mouths/eyes layers with pivots), parametric puppets are the pre-V1 fallback. Proofs: `output/rig-animation-proof.mp4`, `output/K001.mp4` (narrator-rig cut, QC pass, 169s on the Muse VM).
- **Tier H (hybrid):** Wan 2.2 diffusion-animates hero shots — characters walk, fly, turn, react through the scene — plus rig closeups for dialogue. A few videos per day.
- **Tier W (Wan spectacle):** every shot Wan-animated, full motion throughout, closest to an anime episode. Overnight batch, flagship pieces.

Honest prototype note: the K001 approval prototype runs in proof mode (illustrated panels + camera moves) because the Mini's models are not installed yet. It proves format, voice, captions and the approval gate. Production animation levels above switch on at V0/V1 on the Mini, and Kartik approves that final animated prototype before the batch locks.

Render-time honesty: Tier R timings are measured in the proof run. Wan timings on the M5 Pro are **estimates until V0 benchmarks run on Kartik's exact machine** (pre-V0 estimate: roughly 15–35 min per 5-second 720p Wan shot; a 6-shot Tier H reel is an overnight job, not a coffee break). The queue design means slow tiers never block fast tiers.

## Install on the Mac Mini (V0)

Full step-by-step: `../V0-mac-setup-runbook.md`. Summary:

1. **Access:** the Mac Mini is not paired with Muse yet (only the MacBook Air shows, offline since 2026-11-14). Two working routes:
   - **Terminal route (recommended):** Kartik runs the runbook's copy-paste blocks in Terminal on the Mini (~15 min of pasting, downloads run unattended). The Muse Mac app cannot run shell commands, so installs cannot be driven through it.
   - **SSH route:** enable Remote Login on the Mini + Tailscale, and Muse drives setup over SSH.
   - Pairing the Mac app (download at ai.meta.com/muse/download, sign in) still helps for file transfer and screen checks.
2. **Base:** Homebrew, Python 3.12, ffmpeg, uv; `~/video-engine` venv.
3. **Brain:** Ollama + `ollama pull qwen3:32b` (already in Kartik's 64GB model pack).
4. **Video:** ComfyUI (MPS) + WanVideoWrapper, VideoHelperSuite, GGUF loader, IPAdapter Plus, ControlNet Aux, Impact Pack. Models in runbook order: Wan 2.2 TI2V-5B → I2V-A14B (GGUF/BF16) → Wan 2.2 Animate → FLUX.2 Klein 4B → Kokoro + Chatterbox. **Mac rule: GGUF or 16-bit weights only; FP8 fails on MPS.**
5. **Validate workflows:** `workflows/README.md` has the `/object_info` validation protocol — node class names vary by WanVideoWrapper version, so V0 verifies all 25 classes before the first render, then confirms exact model filenames into `config.json` → `comfy_models`.
6. **Benchmark:** same test shot across models (runbook §5). Measured numbers replace every estimate in this guide.

## Daily operation

```sh
cd ~/video-engine/local-engine-pack

# 1. Make the approval prototype (once, after any voice/character change)
python3 make_reel.py --story K001

# 2. Kartik watches output/K001.mp4 → approves → lock the template
python3 queue.py approve --story K001

# 3. Create hundreds (resumable, QC-gated, retries failures once)
python3 queue.py run --batch 100
python3 queue.py run --batch 60 --bank stories/comedy_bank.json

# 4. Check the digest anytime
python3 queue.py status
```

Production hardening before batch: set `allow_template_fallback`, `allow_sheet_fallback` to `false` in `config.json` so missing local services fail loudly instead of degrading. Hindi voice lines come from the Ollama brain in production (the template fallback writes English/Hinglish lines only).

## Voice lock (Kartik's choice)

Auditions in `voice-auditions/` (V1 storyteller, V2 wise narrator, V3 warm female, V4 deep epic, V5 comedy creator) let Kartik pick the direction by ear. On the Mini, the locked local voice is one of:

- **Chatterbox clone** from Kartik's own 5–10s clip, or a fictional reference he picks — most "his" voice, Hindi-capable via the multilingual checkpoint (verify in V0).
- **Kokoro preset** matched to the audition direction — fastest, zero recording needed.

Then set `voice.engine` + the command template in `config.json`, re-make the prototype, approve once.

## Character lock (Kartik's choice)

Options in `characters/`: Kahani narrator host, flat-cartoon duo, storybook sheet (Lakshman sample), plus earlier persona sheets (anime roommates, cat+robot podcast, plush duo, mid-century duo). Kartik can also describe his own characters in words or share a reference image — the engine builds a Character Bible (turnaround, 12 expressions, outfit/palette lock) from it, then every keyframe is generated against that reference so faces cannot drift.

## Files

- `config.json` — every choice Kartik owns
- `engine.py` — brain / voice / keyframes / motion / QC pipeline
- `make_reel.py` — one video (the approval prototype)
- `queue.py` — approve-once gate + batch-of-hundreds queue
- `stories/` — 100 Kahani + 60 comedy story bank
- `workflows/` — ComfyUI API templates (Wan I2V, FLUX keyframes) + validation README
- `characters/` — character sheets
- `voice-auditions/` — voice samples to pick from
- `output/` — finished videos + manifests + queue state

## Cost and time (all local, on Kartik's Mini)

**Software and models: ₹0.** Wan 2.2, Kokoro, FLUX.2 Klein 4B (Apache 2.0), Chatterbox (MIT), ComfyUI, Ollama — no subscriptions, no API keys, no per-video fees. After the one-time model downloads (~80–120GB), the engine runs fully offline on the Mini.

**Electricity is the only running cost.** Apple rates the M5 Pro 64GB mini at 6W idle / 145W maximum (wall-measured); sustained local-AI load typically sits near ~50W. At ₹8/kWh (plug in the actual home tariff to rescale):

| Reel type | Time per reel | Electricity per reel |
|---|---|---|
| Tier R (daily volume) | ~2–4 min all-in (estimate) | ~2 paise |
| Tier H (Wan hero shots + rig) | ~1–2 hours (estimate) | ~60 paise |
| Tier W (full Wan spectacle) | ~1.5–3.5 hours (estimate) | ~₹1.20 |
| Batch of 100 Tier R | ~5 hours | ~₹2 total |
| Mini left on 24/7 at absolute max | — | 3.48 kWh/day ≈ ₹28/day ceiling; idle ≈ ₹1/day |

**Measured vs estimate, honestly:** the Tier R render step is measured — 152.6s for the 29.3s K001 prototype on the Muse VM (1.5 CPU); the M5 Pro is far faster, so the 2–4 min all-in Tier R figure (script + keyframes + voice + render) is an estimate until V0 benchmarks run on Kartik's machine. Wan timings (15–35 min per 5s shot) are pre-V0 estimates extrapolated from M5-class MLX references; V0 replaces them with measured M5 Pro numbers before any batch promise is made on Tier H/W.

**Time to first reel on the Mini:** ~15 min of Kartik's Terminal pasting + model downloads (100GB ≈ 2.2h at 100 Mbps, ≈45 min at 300 Mbps, unattended) + ~30 min benchmarks → first prototype same day, first 100-reel Tier R batch the next day.

## Licensing (monetisation-safe)

Wan 2.2 Apache 2.0 · Kokoro Apache 2.0 · Chatterbox MIT · FLUX.2 Klein 4B Apache 2.0. Avoid F5-TTS (non-commercial weights) and FLUX.2 dev/Klein 9B (non-commercial). Stories are public-domain epics/folk/history with original scripts and art. Disclose AI-generated content per platform policy; original narration/editing keeps monetisation safe.
