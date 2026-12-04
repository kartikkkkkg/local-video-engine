# V0 — Mac Mini Setup & Benchmark Runbook

Goal: prove the local video pipeline on the Mac Mini M5 Pro 64GB with measured render times, then produce the first 5-second test shot. Video first; script agents and publishing come later.

## 0. Access path (pick one)
- **Paired Mac**: pair the Mac Mini with Muse so setup and benchmarks can be driven remotely. Current device list shows only the MacBook Air (offline since 2026-11-14); the Mac Mini is not paired yet.
- **Run it yourself**: run the commands below on the Mac Mini and share the benchmark table back.

## 1. Base install
```sh
# Homebrew (skip if installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install python@3.12 ffmpeg git uv
mkdir -p ~/video-engine && cd ~/video-engine
uv venv --python 3.12 .venv && source .venv/bin/activate
```

## 2. ComfyUI (MPS) + nodes
```sh
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI && pip install -r requirements.txt
cd custom_nodes
git clone https://github.com/ltdrdata/ComfyUI-Manager.git
git clone https://github.com/kijai/ComfyUI-WanVideoWrapper.git
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git
git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus.git
git clone https://github.com/Fannovel16/comfyui_controlnet_aux.git
git clone https://github.com/ltdrdata/ComfyUI-Impact-Pack.git
git clone https://github.com/city96/ComfyUI-GGUF.git
cd .. && python main.py --listen 127.0.0.1 --port 8188
```
On Mac, prefer GGUF or 16-bit weights; FP8 does not save memory on MPS.

## 3. MLX voice stack
```sh
pip install mlx mlx-lm
# Kokoro (fast preset voices) and Chatterbox (cloned character voice) via their MLX ports;
# verify current install commands from each project's README before running.
```

## 4. Starter models (download in this order)
1. **Wan 2.2 TI2V-5B** — daily driver, 720p, fits comfortably. Repo: `Wan-AI/Wan2.2-TI2V-5B`
2. **Wan 2.2 I2V-A14B (GGUF)** — final quality image-to-video. Repo: `Wan-AI/Wan2.2-I2V-A14B`
3. **Wan 2.2 Animate** — performance transfer for acted shots.
4. **FLUX.2 Klein 4B** (Apache 2.0) — keyframes + native multi-reference character consistency.
5. **SDXL anime checkpoint** (verify commercial licence) — style/character LoRA lane.
6. **Kokoro-82M + Chatterbox** — voices. Avoid F5-TTS (non-commercial weights).

Use `huggingface-cli download <repo> --local-dir models/<name>` or ComfyUI Manager's model browser. Record exact file sizes and versions in the manifest.

## 5. Benchmark protocol (record every number)
For each video model, render the same test: one approved Kabir & Meera keyframe, 5 seconds, 720×1280, /PushIn shot.
- Wall-clock time, peak memory (Activity Monitor), steps, sampler settings, seed.
- Quality check: face drift, hand errors, camera-move adherence, style hold.
- Repeat with /SideTracking and /CraneOut. WhipPan is an edit transition, not a generation.
Output: a table of model × shot × minutes. This replaces all estimates with M5 Pro facts.

## 6. First test shot gate
Pass = same faces as the character sheet, clean camera move, no morphing, style holds for 5s.
Fail = adjust keyframe/LoRA/prompt and re-render; log the failure mode in the manifest.

## 7. Shot presets (from the reference system)
| Shot | Wan prompt pattern (Motion + Camera) |
|---|---|
| /Pan | subject walks slowly; camera pans right, smooth |
| /PushIn | subject reacts; slow push-in to close-up |
| /OTS | over-the-shoulder framing; slight dolly-in |
| /WhipPan | edit transition (blur pan between shots) |
| /SideTracking | subject walks; lateral tracking shot |
| /SCurveTracking | subject moves diagonally; curved tracking |
| /LowAngle | low-angle framing; slow tilt up |
| /POV | first-person framing; handheld drift |
| /PushOut | subject still; slow pull-back reveal |
| /ReverseTracking | subject advances; reverse tracking |
| /TwoShot | both subjects interact; static locked, gentle push |
| /CraneOut | crane up and pull back to wide reveal |

## 8. After V0
V1 Character Bible + LoRAs → V2 first 35–45s reel → V3 one-command pipeline → script agents + publishing. The Mac can render 24/7; queue final A14B renders overnight.
