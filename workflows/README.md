# ComfyUI API Workflow Templates — Local Video Engine

Templates for Kartik's Mac Mini M5 Pro 64GB: ComfyUI on MPS, kijai's
ComfyUI-WanVideoWrapper for Wan 2.2 image-to-video, FLUX.2 Klein for
keyframes. Written 2026-12-04. **These are templates, not yet run on the
Mac.** Every node class and input name must be validated against the
installed versions in V0 before the first real render (protocol below).

## Files

| File | Purpose |
|---|---|
| `wan_i2v_api.json` | Wan 2.2 image-to-video: one approved keyframe + Motion+Camera prompt → one ~5s shot (81 frames @ 24fps, 720×1280) → MP4 |
| `keyframe_flux_api.json` | FLUX.2 Klein keyframe: character reference image + prompt → one 720×1280 keyframe PNG |

Both files are in ComfyUI **API format**: a flat JSON object keyed by node
id, each node `{"class_type": ..., "inputs": {...}}`, links written as
`["<node_id>", <output_index>]`. That is the format `POST /prompt`
accepts — not the UI format with node positions. In the ComfyUI frontend
this format comes from **Workflow → Export (API)**; use that export to
regenerate these files after any GUI fix, so the templates always match
the installed nodes.

## How the engine uses them

1. Load the JSON, replace every `__PLACEHOLDER__` token and the numeric
   fields listed below.
2. Validate class names and required inputs against `GET /object_info`
   (see V0 protocol). Fail the job before queueing if anything drifted.
3. Upload input images with `POST /upload/image`; use the returned
   filename in the `LoadImage` node.
4. `POST /prompt` with `{"prompt": <workflow>, "client_id": "..."}`.
   The response carries `prompt_id` (and `node_errors` when validation
   fails — read it, it names the exact node and input).
5. Poll `GET /history/<prompt_id>` (or listen on `/ws`), then fetch
   outputs from `/view?filename=...&subfolder=...&type=output`.

## Placeholders — `wan_i2v_api.json`

| Token / field | Node (id) | Replace with | Mac guidance |
|---|---|---|---|
| `__INPUT_KEYFRAME_IMAGE__` | LoadImage (1) `image` | Filename returned by `/upload/image` for the approved keyframe | Keyframe should already be 720×1280 (generate it with `keyframe_flux_api.json`); resize first if it is not |
| `__CLIP_VISION_MODEL__` | CLIPVisionLoader (2) `clip_name` | CLIP ViT-H file in `models/clip_vision/`, e.g. `clip_vision_h.safetensors` | Exact filename from `GET /models/clip_vision` |
| `__WAN_VAE__` | WanVideoVAELoader (4) `model_name` | e.g. `Wan2_1_VAE_bf16.safetensors` | BF16 VAE is fine on MPS |
| `width` 720 / `height` 1280 | WanVideoImageToVideoEncode (5) | Shot size; keep multiples of 16 | 720×1280 portrait for reels; draft at 480×832 if renders are slow |
| `num_frames` 81 | WanVideoImageToVideoEncode (5) | Frame count, 4n+1 pattern (81 ≈ 3.4s @24fps; use 121 for ~5s) | Longer = slower + more memory; benchmark in V0 |
| `__T5_ENCODER__` | LoadWanVideoT5TextEncoder (6) `model_name` | e.g. `umt5-xxl-enc-bf16.safetensors` | BF16 (or GGUF encoder via the wrapper's GGUF path); avoid FP8 text encoders until tested on MPS |
| `__MOTION_CAMERA_PROMPT__` | WanVideoTextEncode (7) `positive_prompt` | One Motion + one Camera move, e.g. "the character laughs and claps; slow push-in to close-up" | One camera move per generation; whip pans are edit transitions, never generations |
| `__NEGATIVE_PROMPT__` | WanVideoTextEncode (7) `negative_prompt` | e.g. "static, frozen, morphing face, extra fingers, subtitles, watermark, low quality" | Only works when `cfg` > 1; speed LoRAs at cfg 1.0 disable it |
| `__WAN_MODEL__` | WanVideoModelLoader (8) `model` | Wan 2.2 model file in `models/diffusion_models/` | **Default: TI2V-5B single model** (daily driver). Use a GGUF build (Q8_0 fits 64GB) or a 16-bit build. **Never an FP8 file on MPS** (see Mac section) |
| `seed` 42 | WanVideoSampler (9) | Per-job seed from the shot manifest | Record it; same seed + same inputs = reproducible shot |
| `steps` 30, `cfg` 6.0, `shift` 5.0, `scheduler` `unipc` | WanVideoSampler (9) | Full-quality defaults | With a LightX2V/Lightning speed LoRA: steps 4–8 total, cfg 1.0 (negative prompt then inactive) |
| `__OUTPUT_PREFIX__` | VHS_VideoCombine (11) `filename_prefix` | e.g. `local-engine/<video_id>/shot_03` | Engine reads the real filename back from `/history` |

Graph spine (verified against WanVideoWrapper docs/examples):
LoadImage → WanVideoClipVisionEncode (identity features) +
WanVideoImageToVideoEncode (VAE latents + size + frames) → `image_embeds`;
LoadWanVideoT5TextEncoder → WanVideoTextEncode → `text_embeds`;
WanVideoModelLoader → WanVideoSampler → WanVideoDecode →
VHS_VideoCombine (VideoHelperSuite).

**Wan 2.2 A14B (final quality) variant:** A14B is a dual high-noise /
low-noise MoE. In the wrapper this becomes two `WanVideoModelLoader`
nodes and two chained `WanVideoSampler` passes: pass 1 (HIGH model,
`start_step` 0 → mid) feeds its `samples` output into pass 2 (LOW model,
mid → end, `denoise_strength` handling per the installed version). Build
that variant in the GUI from kijai's shipped 2.2 example workflow, export
(API), and save it beside this file as `wan_i2v_a14b_api.json`. Do not
hand-invent the split settings; copy them from the example that ships
with the installed wrapper version.

## Placeholders — `keyframe_flux_api.json`

| Token / field | Node (id) | Replace with | Mac guidance |
|---|---|---|---|
| `__FLUX_MODEL__` | UNETLoader (1) `unet_name` | FLUX.2 Klein 4B diffusion model, BF16 build | **BF16, not FP8** — FP8 fails on MPS with `Undefined type Float8_e4m3fn`. GGUF alternative: swap node 1 for `UnetLoaderGGUF` (ComfyUI-GGUF) and use a Q8_0/Q6_K file |
| `__TEXT_ENCODER__` | CLIPLoader (2) `clip_name` | `qwen_3_4b.safetensors` (Klein 4B) | `type` must stay `flux2` — the `flux` type fails at the sampler for Klein. (Klein 9B uses `qwen_3_8b…` instead) |
| `__FLUX2_VAE__` | VAELoader (3) `vae_name` | `flux2-vae.safetensors` | FLUX.2 has its own VAE; do not substitute the FLUX.1 `ae.safetensors` |
| `__CHARACTER_REFERENCE_IMAGE__` | LoadImage (4) `image` | Uploaded character-sheet / hero reference filename | One reference per generation in this template; chain a second `ReferenceLatent` for a second character |
| `__KEYFRAME_PROMPT__` | CLIPTextEncode (7) `text` | Scene prompt naming the character + action + set, e.g. "the same character from the reference, laughing at a cafe table, warm light" | Klein reads references in-context (Kontext-style): describe the *scene*, identity comes from the reference |
| `width` 720 / `height` 1280 | EmptyFlux2LatentImage (11) | Keyframe size | Portrait 720×1280 matches the Wan template |
| `seed` 42 | KSampler (13) | Per-job seed | Record in the manifest |
| `steps` 4, `cfg` 1.0, `er_sde`/`simple`, AuraFlow `shift` 3.0 | KSampler (13) + ModelSamplingAuraFlow (12) | Klein **distilled** operating point | Klein **base** models need ~50 steps and cfg ~5 instead — check which file was downloaded |
| `__OUTPUT_PREFIX__` | SaveImage (15) `filename_prefix` | e.g. `local-engine/<video_id>/keyframe_03` | Engine reads the real filename back from `/history` |

Character reference mechanism: LoadImage → ImageScaleToTotalPixels (1 MP)
→ VAEEncode → `ReferenceLatent` chained into **both** the positive and
the zeroed negative conditioning. These are core ComfyUI nodes
(`ReferenceLatent`, `EmptyFlux2LatentImage` are FLUX.2-era core nodes —
an up-to-date ComfyUI is required). This native in-context reference
holds identity better for Klein than IP-Adapter-style embeddings.

### IP-Adapter reference (the SDXL path, and the FLUX caveat)

- **SDXL + IPAdapter Plus (mature, recommended fallback):** if keyframes
  move to an SDXL anime checkpoint (Illustrious/Animagine class), the
  character-reference chain is: `CheckpointLoaderSimple` →
  `IPAdapterUnifiedLoader` (or `IPAdapterModelLoader` +
  `CLIPVisionLoader` wired manually) → `IPAdapterAdvanced`
  (`model`, `ipadapter`, `image` = reference; `weight` ≈ 0.8 to start,
  `weight_type` `linear`, `combine_embeds` `concat`, `start_at` 0.0,
  `end_at` 1.0, `embeds_scaling` default) → `KSampler`. IP-Adapter
  weights live in `models/ipadapter/`, CLIP Vision in
  `models/clip_vision/` (e.g. `ip-adapter-plus_sdxl_vit-h` +
  CLIP-ViT-H-14). Build this variant in the GUI and Export (API) rather
  than hand-writing it.
- **FLUX IP-Adapter (XLabs) — do not use for production yet:** the XLabs
  nodes (`LoadFluxIPAdapter` — note the shipped input-name typo
  `ipadatper` — and `ApplyFluxIPAdapter` with `ip_scale`) target
  FLUX.1 [dev], are labelled beta by their authors, and their weights
  carry the FLUX.1 [dev] non-commercial licence. Compatibility with
  FLUX.2 Klein is unverified. For a monetised channel this path fails on
  licence alone; the native `ReferenceLatent` route above replaces it.

## Mac rules (M5 Pro 64GB, MPS)

- **FP8 does not work on MPS.** FP8 (`float8_e4m3fn`) weights stop with
  `Undefined type Float8_e4m3fn` at the first linear layer — an
  unsupported dtype, not a memory problem; lowering resolution or steps
  does not fix it. Download **BF16/FP16 or GGUF** builds of every model.
  (One measured exception: an `fp8_scaled` *text encoder* ran on MPS in
  one report — treat that as luck, not a rule, and test before relying
  on it.)
- **GGUF route:** WanVideoWrapper's `WanVideoModelLoader` loads GGUF
  weights natively (quantization via its GGUF linear path). For FLUX,
  ComfyUI-GGUF provides `UnetLoaderGGUF` (replaces `UNETLoader`) and
  `CLIPLoaderGGUF`; GGUF files go in `models/unet` /
  `models/diffusion_models` per the installed loader's enum — confirm
  with `GET /models/...` and `/object_info/UnetLoaderGGUF`. With 64GB
  unified memory, Q8_0 is the quality-first choice; Q4_K_S only if
  benchmarks demand it.
- **Attention:** keep `attention_mode: sdpa` everywhere on Mac.
  Flash/Sage attention paths assume CUDA/Triton.
- **Memory:** `load_device: offload_device` + `force_offload: true` in
  the templates keep one stage resident at a time; unified memory is
  shared, so render time — not RAM — is the constraint. Tiled VAE is on
  in both encode and decode nodes.
- **MPS fallback:** if an op is unsupported on MPS, start ComfyUI with
  `PYTORCH_ENABLE_MPS_FALLBACK=1` (slower CPU fallback for that op)
  rather than switching model files blindly.
- **Stock WanVideoWrapper on MPS has reported crashes** in community
  reports; if the stock install crashes on the Mini, check for
  MPS-patched forks/patches before debugging the workflow JSON. The JSON
  is not the suspect until `/object_info` validation passes and a GUI
  run of the same graph works.

## V0 validation protocol (run once, before any batch)

Node names and input names **change between WanVideoWrapper and
ComfyUI versions**. The engine's ComfyUI client must validate before the
first run, and again after every ComfyUI/wrapper update:

```sh
# 1. Server alive + version
curl -s http://127.0.0.1:8188/system_stats

# 2. Every class_type used by the templates must exist.
#    A 404 / empty result = that pack is not installed; install via
#    ComfyUI Manager, restart, re-check. Never guess a replacement name.
for c in LoadImage CLIPVisionLoader WanVideoClipVisionEncode WanVideoVAELoader \
  WanVideoImageToVideoEncode LoadWanVideoT5TextEncoder WanVideoTextEncode \
  WanVideoModelLoader WanVideoSampler WanVideoDecode VHS_VideoCombine \
  UNETLoader CLIPLoader VAELoader ImageScaleToTotalPixels VAEEncode \
  CLIPTextEncode ReferenceLatent ConditioningZeroOut EmptyFlux2LatentImage \
  ModelSamplingAuraFlow KSampler VAEDecode SaveImage; do
  echo "== $c"; curl -s "http://127.0.0.1:8188/object_info/$c" | head -c 200; echo
done

# 3. Required input names per node (compare against the template JSON;
#    add/remove inputs to match the installed version exactly)
curl -s http://127.0.0.1:8188/object_info/WanVideoSampler \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d['WanVideoSampler']['input']['required'].keys())); print(sorted(d['WanVideoSampler']['input'].get('optional',{}).keys()))"

# 4. Real model filenames on disk (never assume a filename)
curl -s http://127.0.0.1:8188/models/diffusion_models
curl -s http://127.0.0.1:8188/models/clip_vision
curl -s http://127.0.0.1:8188/models/vae
```

If any input name differs from the templates, fix the graph **in the
ComfyUI GUI** (load the JSON, repair the red nodes, run once), then
**Workflow → Export (API)** and overwrite the template file. The exported
file is the new truth; record the ComfyUI + WanVideoWrapper versions in
the engine manifest next to it.

Inputs in these templates that are most likely to drift and must be
checked first: `WanVideoClipVisionEncode` (optional strength/crop
inputs), `WanVideoImageToVideoEncode` (optional strength/end-image
inputs), `WanVideoTextEncode` (device/offload inputs),
`WanVideoVAELoader` (`precision` values), `VHS_VideoCombine` (required
fields grow between VideoHelperSuite versions), `ImageScaleToTotalPixels`
(input names), `ModelSamplingAuraFlow` (`shift`).

## Queue one test job (exact curl sequence)

```sh
cd ~/workspace/goals/local-video-engine-automated-funny-reels-channel/files/local-engine-pack/workflows

# 1. Upload the keyframe; note the returned "name"
curl -s -F image=@/path/to/keyframe.png http://127.0.0.1:8188/upload/image

# 2. Fill placeholders and wrap as a /prompt payload
python3 - <<'PY'
import json
wf = json.load(open("wan_i2v_api.json"))
wf["1"]["inputs"]["image"] = "keyframe.png"          # name from step 1
wf["2"]["inputs"]["clip_name"] = "clip_vision_h.safetensors"
wf["4"]["inputs"]["model_name"] = "Wan2_1_VAE_bf16.safetensors"
wf["6"]["inputs"]["model_name"] = "umt5-xxl-enc-bf16.safetensors"
wf["7"]["inputs"]["positive_prompt"] = "the character laughs and claps; slow push-in to close-up"
wf["7"]["inputs"]["negative_prompt"] = "static, frozen, morphing face, extra fingers, subtitles, watermark, low quality"
wf["8"]["inputs"]["model"] = "REPLACE_WITH_INSTALLED_WAN_MODEL_FILENAME"
wf["11"]["inputs"]["filename_prefix"] = "local-engine/test/shot_01"
json.dump({"prompt": wf, "client_id": "local-video-engine"}, open("/tmp/payload.json", "w"))
print("payload written")
PY

# 3. Queue it (response: {"prompt_id": "...", "number": n, "node_errors": {...}})
curl -s -X POST http://127.0.0.1:8188/prompt \
  -H "Content-Type: application/json" -d @/tmp/payload.json

# 4. Poll until outputs appear ({} = still running)
curl -s http://127.0.0.1:8188/history/<prompt_id>

# 5. Download the MP4 named in the history outputs
curl -s "http://127.0.0.1:8188/view?filename=<filename>&subfolder=<subfolder>&type=output" -o shot_01.mp4
```

If step 3 returns `node_errors`, do not retry blindly: the error names
the node and input that failed validation. Fix that one thing (usually a
renamed input or a model filename that is not on disk), re-export from
the GUI if the graph shape changed, and queue again.

## Uncertainties carried into V0 (explicit)

1. Exact optional-input names on `WanVideoClipVisionEncode`,
   `WanVideoImageToVideoEncode`, `WanVideoTextEncode` and
   `VHS_VideoCombine` vary by version; templates include only the
   inputs verified in current docs/examples. `/object_info` decides.
2. Whether the installed WanVideoWrapper build runs cleanly on MPS
   stock, or needs an MPS patch/fork. Test with one 25-frame draft
   before any 81-frame job.
3. Wan 2.2 A14B dual-pass split settings in the wrapper (steps split,
   cfg per pass) must be copied from the example workflow shipped with
   the installed version, not from this README.
4. FLUX.2 Klein distilled vs base operating point (4 steps/cfg 1 vs
   ~50 steps/cfg ~5) depends on which file is downloaded; the template
   assumes distilled 4B.
5. `ModelSamplingAuraFlow` shift 3.0 and `er_sde`/`simple` are the
   documented Klein 4B operating point from community presets; confirm
   against ComfyUI's shipped FLUX.2 template in V0.
6. Render times on the M5 Pro are unmeasured until V0 benchmarks run;
   nothing in these templates promises a per-shot duration.

## Sources (checked 2026-12-04)

- ComfyUI API format + `/prompt` lifecycle: https://freakyjolly.com/comfyui-api-python-guide/ and https://andrewaltimit.github.io/Documentation/docs/ai-ml/production-pipelines.html
- Official server routes incl. `/object_info`: https://docs.comfy.org/development/comfyui-server/comms_routes
- WanVideoWrapper node spine (ModelLoader/TextEncode/ImageToVideoEncode/ClipVisionEncode/Sampler/Decode): https://deepwiki.com/kijai/ComfyUI-WanVideoWrapper and https://github.com/slavasexton/comfyui-agent-kit/blob/HEAD/docs/KIJAI.md
- WanVideoSampler inputs/defaults: https://comfy.icu/node/WanVideoSampler ; WanVideoModelLoader inputs: https://comfy.icu/node/WanVideoModelLoader
- WanVideoDecode API inputs (tiling fields): https://comfy.org/hub/workflows/singing-character/
- Apple Silicon Wan settings (num_frames, tiled_vae, sdpa, offload): https://github.com/broliix/comfyui-wan22-apple-silicon/blob/HEAD/README.md
- FLUX.2 Klein loaders/encoders/VAE and distilled settings: https://neurocanvas.net/blog/flux-2-klein-comfyui-guide/ and https://app.unpkg.com/comfyui-mcp@0.52.69/files/plugin/skills/flux-txt2img/SKILL.md
- FLUX.2 ReferenceLatent + EmptyFlux2LatentImage native reference path: https://comfy.icu/node/VNCCS_Flux_Klein_Encoder and https://github.com/mehranmarxian/openlayer/blob/HEAD/docs/multi-reference-composition.md
- IPAdapterAdvanced inputs and SDXL pairing: https://raw.githubusercontent.com/CapsAdmin/ComfyUI_IPAdapter_plus/main/NODES.md
- FLUX IP-Adapter (XLabs) beta + licence caveat: https://eastondev.com/blog/en/posts/ai/20260821-comfyui-ipadapter-guide/ and https://comfy.icu/node/ApplyFluxIPAdapter?url_source=baike.tongsou.com
- FP8-on-MPS failure and BF16/GGUF workarounds: https://zenn.dev/acs_developer/articles/apple-silicon-mps-float8-e4m3fn-workaround?locale=en and https://lilting.ch/en/articles/ltx2-wan22-mac-local-video-gen
