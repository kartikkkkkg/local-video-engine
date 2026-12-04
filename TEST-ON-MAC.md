# Test the Local Video Engine on your Mac

Two tests. Test 1 takes ~5 minutes and needs no AI models. Test 2 installs the full local model stack (V0) and runs a real batch.

## Test 1 — 5-minute proof (no models needed)

1. Clone the repo:

```sh
git clone https://github.com/kartikkkkkg/local-video-engine.git ~/video-engine
```

2. Open Terminal on the Mac and paste:

```sh
brew install python@3.12 ffmpeg uv
cd ~/video-engine
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
time python3 make_reel.py --story K001 --bank stories/proof_k001.json --voice-file voice-auditions/K001-full-narration-V1.mp3
open output/K001.mp4
```

(If `brew` is missing, install Homebrew first from brew.sh, then rerun. `uv` is used instead of `python3 -m venv` + `pip` because a broken Homebrew Python can fail at the `ensurepip` step and leave the venv without pip — uv bypasses that entirely. If you already created a broken `.venv`, delete it first: `rm -rf .venv`.)

**What you should see:** the command prints JSON ending with `"pass": true`, and the video plays — a 29-second Hindi Kahani reel, Lakshman story art with a narrator rig gesturing and lip-syncing in the corner, captions, music. The `time` output is your Mini's first real benchmark (my small VM took 169 seconds; your M5 Pro should be far faster — send me the number).

3. Test the approve-once gate:

Run these one at a time (no trailing comments — interactive zsh passes `#` text as arguments):

```sh
python3 queue.py run --batch 1
python3 queue.py approve --story K001
python3 queue.py status
```

The first must refuse with "No prototype approval found". The second locks the template.

If the first command refuses and the second locks, the gate works exactly as designed.

**Troubleshooting:** `python3: command not found` → the brew line didn't finish; rerun it. `pip install` errors → run `pip install --upgrade pip` first. Captions look tiny → tell me; the engine now checks macOS Arial/Helvetica paths, so this should not happen.

## Test 2 — full local models (V0, same day)

Follow `../V0-mac-setup-runbook.md` block by block. In short:

1. Ollama: install from ollama.com, then `ollama pull qwen3:32b` (the script brain).
2. ComfyUI + nodes + models per runbook §§2–4 (Wan 2.2, FLUX.2 Klein 4B, Kokoro/Chatterbox; GGUF/BF16 only on Mac).
3. Validate the workflow templates against your ComfyUI (`workflows/README.md` has the exact `/object_info` checks) and put the real model filenames into `config.json` → `comfy_models`.
4. Benchmark one test shot (runbook §5) and send me the timings.
5. Lock your voice: audition Kokoro presets or clone from a 5–10s clip with Chatterbox; set `voice.engine` in `config.json`. Set `allow_template_fallback` and `allow_sheet_fallback` to `false` for production.
6. Make the final prototype, approve it once, then create the batch:

```sh
python3 make_reel.py --story K001
python3 queue.py approve --story K001
python3 queue.py run --batch 3
python3 queue.py status
```

Three QC-passed reels in `output/` = the system is live on your Mini. Scale `--batch 100` whenever ready.

## What to send back to Muse

- Test 1: the `time` number + whether QC passed + the gate refusal line.
- Test 2: benchmark timings, any error text verbatim, and `queue.py status` output.
