#!/usr/bin/env python3
"""Local Video Engine core.

Runs entirely on Kartik's Mac Mini with local models:
  brain     -> Ollama (qwen3:32b) writes scene scripts from the story bank
  keyframes -> ComfyUI (FLUX.2 Klein / SDXL + character reference) approves stills
  motion    -> Tier R code/rig renderer (daily volume) or Wan 2.2 via ComfyUI (hero shots)
  voice     -> Chatterbox clone / Kokoro presets (local), Piper emergency fallback
  qc        -> ffprobe checks + optional local vision model consistency check

Proof mode (allow_*_fallback in config) runs anywhere with sheet panels +
code camera moves + a pre-rendered voice file, so the approval prototype can
be produced before the Mini services are up. Production batch mode should set
fallbacks off so failures surface instead of silently degrading.
"""
import hashlib, json, math, os, subprocess, sys, time, urllib.request, urllib.error, wave

PACK = os.path.dirname(os.path.abspath(__file__))

def load_config(path=None):
    path = path or os.path.join(PACK, "config.json")
    with open(path) as f:
        return json.load(f)

def pack_path(p):
    return p if os.path.isabs(p) else os.path.join(PACK, p)

def http_json(url, payload=None, timeout=30):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

# ---------------------------------------------------------------- brain
MOVES_CYCLE = ["PushIn", "Pan", "TwoShot", "WhipPan", "SideTracking", "CraneOut"]

def template_script(story):
    """Deterministic fallback: story beats -> scenes. Used when Ollama is absent."""
    beats = story.get("beats") or [story.get("hook_roman") or story.get("hook", "")]
    scenes = []
    for i, b in enumerate(beats):
        scenes.append({
            "caption": b,
            "voice_text": story.get("voice_beats", beats)[i] if i < len(story.get("voice_beats", beats)) else b,
            "move": MOVES_CYCLE[i % len(MOVES_CYCLE)],
            "visual": story.get("visuals", [""] * len(beats))[i] if i < len(story.get("visuals", [])) else "",
        })
    return {"story_id": story["id"], "title": story.get("title", story["id"]), "scenes": scenes,
            "end_card": story.get("end_card", "FOLLOW FOR MORE")}

def ollama_script(story, cfg):
    b = cfg["brain"]
    prompt = (
        "You write 25-35 second vertical story reels. Return ONLY JSON: "
        '{"scenes":[{"caption":"roman Hinglish caption","voice_text":"Hindi Devanagari narration line",'
        '"move":"one of PushIn Pan TwoShot WhipPan SideTracking CraneOut","visual":"keyframe image prompt"}]}. '
        "Scene 1 must be the question hook. Last scene must deliver the answer payoff. "
        f"Story: {json.dumps(story, ensure_ascii=False)}"
    )
    out = http_json(b["ollama_url"].rstrip("/") + "/api/generate",
                    {"model": b["model"], "prompt": prompt, "stream": False, "format": "json"}, timeout=300)
    parsed = json.loads(out["response"])
    parsed["story_id"] = story["id"]
    parsed.setdefault("title", story.get("title", story["id"]))
    parsed.setdefault("end_card", story.get("end_card", "FOLLOW FOR MORE"))
    return parsed

def make_script(story, cfg):
    if cfg["brain"].get("engine") == "ollama":
        try:
            return ollama_script(story, cfg), "ollama:" + cfg["brain"]["model"]
        except Exception as e:
            if not cfg["brain"].get("allow_template_fallback"):
                raise RuntimeError(f"Ollama brain failed: {e}")
            print(f"[brain] Ollama unavailable ({e}); template fallback", file=sys.stderr)
    return template_script(story), "template"

# ---------------------------------------------------------------- voice
def audio_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())

def synth_voice(script, cfg, workdir):
    """Returns (voice_wav_path, engine_label). Supports file / piper / kokoro / chatterbox."""
    v = cfg["voice"]
    engine = v.get("engine", "file")
    full_text = " ".join(s["voice_text"] for s in script["scenes"])
    out = os.path.join(workdir, "voice.wav")
    if engine == "file":
        src = pack_path(v["file"])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", "22050", "-ac", "1", out], check=True)
        return out, "file:" + os.path.basename(src)
    if engine == "piper":
        piper = os.path.expanduser("~/workspace/tools/piper-venv/bin/piper")
        model = os.path.expanduser(v["piper_model"])
        subprocess.run([piper, "--model", model, "--output_file", out],
                       input=full_text.encode(), check=True, capture_output=True)
        return out, "piper"
    if engine in ("kokoro", "chatterbox"):
        # Local MLX voice CLIs on the Mac. Command templates are set in config
        # after the Mini audition locks the exact local voice.
        cmd = v.get(engine + "_command")
        if not cmd:
            raise RuntimeError(
                f"voice.{engine}_command not set. On the Mac Mini, audition local voices, "
                f"then set the command template with {{text_file}} and {{out}} placeholders.")
        text_file = os.path.join(workdir, "voice.txt")
        open(text_file, "w").write(full_text)
        subprocess.run(cmd.format(text_file=text_file, out=out, voice_id=v.get("voice_id", "")),
                       shell=True, check=True)
        return out, engine + ":" + str(v.get("voice_id", ""))
    raise RuntimeError(f"Unknown voice engine: {engine}")

# ---------------------------------------------------------------- comfyui
class Comfy:
    def __init__(self, base):
        self.base = base.rstrip("/")

    def object_info(self):
        return http_json(self.base + "/object_info", timeout=15)

    def validate_classes(self, workflow):
        info = self.object_info()
        missing = sorted({n["class_type"] for n in workflow.values() if n["class_type"] not in info})
        if missing:
            raise RuntimeError(f"ComfyUI is missing node classes {missing}. Install/verify node packs (V0).")
        return True

    def queue(self, workflow):
        return http_json(self.base + "/prompt", {"prompt": workflow}, timeout=30)["prompt_id"]

    def wait_output(self, prompt_id, timeout_s=3600):
        t0 = time.time()
        while time.time() - t0 < timeout_s:
            hist = http_json(f"{self.base}/history/{prompt_id}", timeout=15)
            if prompt_id in hist:
                outs = hist[prompt_id].get("outputs", {})
                files = []
                for node_out in outs.values():
                    for key in ("images", "gifs", "videos"):
                        for item in node_out.get(key, []):
                            files.append(item)
                if files:
                    return files
            time.sleep(5)
        raise TimeoutError(f"ComfyUI job {prompt_id} timed out")

    def upload_image(self, local_path):
        """Upload a local image into ComfyUI's input dir; returns the stored filename."""
        import uuid
        boundary = "----engine" + uuid.uuid4().hex
        fname = os.path.basename(local_path)
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{fname}\"\r\n"
                "Content-Type: image/png\r\n\r\n").encode() + open(local_path, "rb").read() + \
               f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(self.base + "/upload/image", data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())["name"]

    def download(self, item, dest):
        q = f"filename={item['filename']}&subfolder={item.get('subfolder','')}&type={item.get('type','output')}"
        with urllib.request.urlopen(self.base + "/view?" + q, timeout=60) as r:
            open(dest, "wb").write(r.read())
        return dest

def fill_workflow(path, replacements, seed=None, width=None, height=None):
    """Fill __PLACEHOLDER__ string inputs and numeric seed/width/height inputs."""
    wf = json.load(open(pack_path(path)))
    for node in wf.values():
        for k, v in list(node["inputs"].items()):
            if isinstance(v, str) and v in replacements:
                node["inputs"][k] = replacements[v]
            elif k == "seed" and seed is not None:
                node["inputs"][k] = seed
            elif k == "width" and width is not None:
                node["inputs"][k] = width
            elif k == "height" and height is not None:
                node["inputs"][k] = height
    leftover = sorted({v for n in wf.values() for v in n["inputs"].values()
                       if isinstance(v, str) and v.startswith("__") and v.endswith("__")})
    if leftover:
        raise RuntimeError(f"Workflow {path} has unfilled placeholders {leftover}. Set them in config comfy_models.")
    return wf

def comfy_replacements(cfg, prompt, ref_image, prefix):
    m = cfg.get("comfy_models", {})
    return {
        "__KEYFRAME_PROMPT__": prompt,
        "__MOTION_CAMERA_PROMPT__": prompt,
        "__NEGATIVE_PROMPT__": m.get("negative_prompt", "blurry, morphing, distorted"),
        "__CHARACTER_REFERENCE_IMAGE__": ref_image,
        "__INPUT_KEYFRAME_IMAGE__": ref_image,
        "__FLUX_MODEL__": m.get("flux_model", ""),
        "__TEXT_ENCODER__": m.get("text_encoder", ""),
        "__FLUX2_VAE__": m.get("flux_vae", ""),
        "__WAN_MODEL__": m.get("wan_model", ""),
        "__WAN_VAE__": m.get("wan_vae", ""),
        "__T5_ENCODER__": m.get("t5_encoder", ""),
        "__CLIP_VISION_MODEL__": m.get("clip_vision", ""),
        "__OUTPUT_PREFIX__": prefix,
    }

# ---------------------------------------------------------------- keyframes
def sheet_panels(sheet_path):
    from PIL import Image
    img = Image.open(sheet_path).convert("RGB")
    w, h = img.size
    ix, iy = int(w * 0.02), int(h * 0.02)
    return [
        img.crop((ix, iy, w // 2 - ix // 2, h // 2 - iy // 2)),
        img.crop((w // 2 + ix // 2, iy, w - ix, h // 2 - iy // 2)),
        img.crop((ix, h // 2 + iy // 2, w // 2 - ix // 2, h - iy)),
        img.crop((w // 2 + ix // 2, h // 2 + iy // 2, w - ix, h - iy)),
    ]

def make_keyframes(script, cfg, workdir):
    """Returns list of PIL images, one per scene. ComfyUI in production, sheet panels in proof."""
    scenes = script["scenes"]
    if cfg["keyframes"].get("engine") == "comfyui":
        try:
            comfy = Comfy(cfg["keyframes"]["comfy_url"])
            frames = []
            from PIL import Image
            ref_name = comfy.upload_image(pack_path(cfg["character_pack"]["sheet"]))
            for i, s in enumerate(scenes):
                prompt = cfg["character_pack"]["style_prompt"] + ". " + (s.get("visual") or s["caption"])
                wf = fill_workflow(cfg["keyframes"]["workflow"],
                                   comfy_replacements(cfg, prompt, ref_name,
                                                      f"{script['story_id']}_kf{i}"),
                                   seed=1000 + i, width=cfg["output"]["width"], height=cfg["output"]["height"])
                comfy.validate_classes(wf)
                pid = comfy.queue(wf)
                item = comfy.wait_output(pid)[0]
                dest = os.path.join(workdir, f"keyframe_{i}.png")
                comfy.download(item, dest)
                frames.append(Image.open(dest).convert("RGB"))
            return frames, "comfyui"
        except Exception as e:
            if not cfg["keyframes"].get("allow_sheet_fallback"):
                raise RuntimeError(f"ComfyUI keyframes failed: {e}")
            print(f"[keyframes] ComfyUI unavailable ({e}); sheet fallback", file=sys.stderr)
    panels = sheet_panels(pack_path(cfg["character_pack"]["sheet"]))
    order = [0, 0, 1, 1, 2, 3]
    return [panels[order[i % len(order)]] for i in range(len(scenes))], "sheet-panels"

# ---------------------------------------------------------------- render (Tier R)
def render_tier_r(script, frames, voice_wav, cfg, out_path, title):
    """Code camera-move renderer: named moves, captions, music, end card. 720x1280, 9:16."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
    W, H, FPS = cfg["output"]["width"], cfg["output"]["height"], cfg["output"]["fps"]

    def font(size):
        for p in ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    F_TITLE, F_CAP, F_TAG, F_MOVE = font(40), font(38), font(24), font(26)
    dur_v = audio_duration(voice_wav)
    dur = dur_v + 1.4
    scenes = script["scenes"]
    total_chars = sum(len(s["caption"]) for s in scenes) or 1
    bounds, acc = [], 0.0
    for s in scenes:
        bounds.append((acc, acc + dur_v * len(s["caption"]) / total_chars)); acc = bounds[-1][1]

    workdir = os.path.dirname(out_path)
    mpath = os.path.join(workdir, "music.wav")
    sr = 22050
    t = np.arange(int(sr * dur)) / sr
    sig = np.zeros_like(t)
    for i, n in enumerate([1, 1.25, 1.5, 2, 1.5, 1.25] * 8):
        m = (t >= i * 0.42) & (t < (i + 1) * 0.42)
        sig[m] += 0.10 * np.sin(2 * np.pi * 208 * n * t[m]) * np.exp(-3 * (t[m] - i * 0.42))
    sig += 0.04 * np.sin(2 * np.pi * 104 * t)
    with wave.open(mpath, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(sig, -1, 1) * 32767).astype(np.int16).tobytes())

    def cover(img, scale=1.0, dx=0, dy=0):
        s = max(W / img.width, H / img.height) * scale
        r = img.resize((int(img.width * s) + 2, int(img.height * s) + 2), Image.LANCZOS)
        x = max(0, min((r.width - W) // 2 + dx, r.width - W))
        y = max(0, min((r.height - H) // 2 + dy, r.height - H))
        return r.crop((x, y, x + W, y + H))

    def move_params(move, p, tt):
        bob = int(7 * math.sin(tt * 2.4))
        if move == "PushIn": return 1.02 + 0.13 * p, 0, bob
        if move == "CraneOut": return 1.16 - 0.14 * p, 0, bob
        if move == "Pan": return 1.10, int(-34 + 68 * p), bob
        if move == "SideTracking": return 1.10, int(38 - 76 * p), bob
        if move == "POV": return 1.08, int(4 * math.sin(tt * 7)), int(4 * math.cos(tt * 6)) + bob
        if move == "LowAngle": return 1.04 + 0.06 * p, 0, int(26 - 30 * p) + bob
        return 1.04 + 0.015 * math.sin(tt * 2.2), int(6 * math.sin(tt * 1.3)), bob

    def frame_for(img, move, p, tt):
        scale, dx, dy = move_params(move, p, tt)
        if img.width / img.height < 1.1:
            return cover(img, scale, dx, dy)
        bg = ImageEnhance.Brightness(cover(img, 1.25).filter(ImageFilter.GaussianBlur(22))).enhance(0.5)
        fw = int(W * scale); fh = int(fw * img.height / img.width)
        bg.paste(img.resize((fw, fh), Image.LANCZOS), ((W - fw) // 2 + dx, (H - fh) // 2 + dy - 40))
        return bg

    def draw_caption(d, text, y=1005):
        words = text.split(); lines, cur = [], ""
        for wd in words:
            if len(cur) + len(wd) < 25: cur = (cur + " " + wd).strip()
            else: lines.append(cur); cur = wd
        if cur: lines.append(cur)
        th = len(lines) * 48 + 22
        d.rounded_rectangle([34, y, W - 34, y + th], 22, fill=(10, 10, 16, 235))
        for i, ln in enumerate(lines):
            tw = d.textlength(ln, font=F_CAP)
            d.text(((W - tw) / 2, y + 11 + i * 48), ln, font=F_CAP, fill=(255, 255, 255))

    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice_wav, "-i", mpath,
        "-filter_complex", "[1:a]volume=1.0[v];[2:a]volume=0.45[m];[v][m]amix=inputs=2:duration=longest[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-aspect", "9:16",
        "-c:a", "aac", "-shortest", out_path], stdin=subprocess.PIPE)
    prev = None
    for f in range(int(dur * FPS)):
        tt = f / FPS
        si = min(len(scenes) - 1, next((i for i, (a, b) in enumerate(bounds) if a <= tt < b), len(scenes) - 1))
        a, b = bounds[si]
        p = max(0.0, min(1.0, (tt - a) / max(0.01, b - a))) if tt < dur_v else 1.0
        move = scenes[si].get("move", "TwoShot")
        frame = frame_for(frames[si], move, p, tt)
        if move == "WhipPan" and prev is not None and tt < dur_v:
            lf = int((tt - a) * FPS)
            if lf < 7:
                frame = Image.blend(prev, frame.filter(ImageFilter.GaussianBlur(6)), lf / 7)
                frame = frame.transform(frame.size, Image.AFFINE, (1, 0, int((7 - lf) * 55), 0, 1, 0))
            else:
                frame = frame_for(frames[si], "TwoShot", p, tt)
        frame = ImageEnhance.Color(frame).enhance(1.06)
        d = ImageDraw.Draw(frame, "RGBA")
        for i in range(12):
            x = (i * 173 - int(tt * 70) * (i % 3 + 1)) % W
            y = (i * 211 + int(tt * 55)) % H
            r = 3 + 2 * math.sin(tt * 3 + i)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 218, 140))
        tw = d.textlength(title, font=F_TITLE)
        d.rounded_rectangle([(W - tw) / 2 - 20, 40, (W + tw) / 2 + 20, 112], 30, fill=(150, 60, 30, 238))
        d.text(((W - tw) / 2, 54), title, font=F_TITLE, fill=(255, 255, 255))
        lab = "/" + move
        lw = d.textlength(lab, font=F_MOVE)
        d.rounded_rectangle([28, 128, 28 + lw + 28, 172], 20, fill=(255, 205, 40, 240))
        d.text((42, 136), lab, font=F_MOVE, fill=(20, 20, 20))
        draw_caption(d, script.get("end_card", "FOLLOW FOR MORE") if tt >= dur_v + 0.2 else scenes[si]["caption"])
        tag = "LOCAL VIDEO ENGINE"
        tw2 = d.textlength(tag, font=F_TAG)
        d.text(((W - tw2) / 2, H - 50), tag, font=F_TAG, fill=(255, 255, 255))
        proc.stdin.write(frame.tobytes())
        prev = frame
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg render failed")
    return out_path

# ---------------------------------------------------------------- rig renderer (Tier R standard)
def _voice_envelope(voice_wav):
    import numpy as np
    with wave.open(voice_wav) as wf:
        sr = wf.getframerate()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(float) / 32768
    def amp(t):
        i = int(t * sr)
        seg = raw[max(0, i - 500): i + 500]
        return float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
    return amp

def _rig_font(size):
    from PIL import ImageFont
    for p in ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _draw_arm(d, x, y, length, angle_deg, width, color, hand_color):
    a = math.radians(angle_deg)
    x2, y2 = x + length * math.cos(a), y + length * math.sin(a)
    d.line([x, y, x2, y2], fill=color, width=width)
    d.ellipse([x2 - width // 2, y2 - width // 2, x2 + width // 2, y2 + width // 2], fill=color)
    d.ellipse([x2 - 12, y2 - 12, x2 + 12, y2 + 12], fill=hand_color)
    return x2, y2

def _draw_narrator(d, cx, cy, t, mouth, gesture):
    """Parametric storyteller host: kurta + maroon vest, lantern, scroll.
    Production replaces this with FLUX part-sheet rigs (see load_parts_rig)."""
    bob = int(5 * math.sin(t * 2.2))
    cy += bob
    skin, kurta, vest, hair = (238, 190, 150), (245, 238, 220), (130, 40, 55), (35, 28, 25)
    gold = (212, 160, 60)
    # soft ground shadow
    d.ellipse([cx - 105, cy + 168, cx + 105, cy + 196], fill=(0, 0, 0, 70))
    # seated body with gold-trimmed vest
    d.rounded_rectangle([cx - 95, cy + 120, cx + 95, cy + 185], 26, fill=(225, 215, 195))
    d.rounded_rectangle([cx - 72, cy - 30, cx + 72, cy + 140], 30, fill=kurta)
    d.rounded_rectangle([cx - 72, cy - 30, cx - 12, cy + 140], 24, fill=vest)
    d.rounded_rectangle([cx + 12, cy - 30, cx + 72, cy + 140], 24, fill=vest)
    d.line([cx - 14, cy - 24, cx - 14, cy + 132], fill=gold, width=4)
    d.line([cx + 14, cy - 24, cx + 14, cy + 132], fill=gold, width=4)
    for i in range(3):
        d.ellipse([cx - 5, cy + 6 + i * 34, cx + 5, cy + 16 + i * 34], fill=gold)
    # left arm holds lantern (glow flickers, flame dances)
    hx, hy = _draw_arm(d, cx - 64, cy + 5, 88, 150 + 5 * math.sin(t * 2.2), 26, kurta, skin)
    flick = 0.75 + 0.25 * math.sin(t * 11) * math.sin(t * 5.3)
    for r in (54, 38, 24):
        d.ellipse([hx - r, hy + 8 - r, hx + r, hy + 8 + r], fill=(255, 190, 80, int(40 * flick)))
    d.arc([hx - 13, hy - 22, hx + 13, hy + 2], 180, 360, fill=(90, 65, 30), width=4)
    d.rounded_rectangle([hx - 18, hy - 6, hx + 18, hy + 32], 7, fill=(90, 65, 30))
    d.rounded_rectangle([hx - 13, hy - 1, hx + 13, hy + 27], 5, fill=(255, 205, 105))
    fl = 3 * math.sin(t * 9)
    d.polygon([(hx - 6, hy + 22), (hx + fl, hy + 4), (hx + 6, hy + 22)], fill=(255, 150, 50))
    # right arm gestures per scene beat
    if gesture == "point":
        ang = -32 + 5 * math.sin(t * 3)
    elif gesture == "wave":
        ang = -118 + 26 * math.sin(t * 7)
    elif gesture == "present":
        ang = -72 + 12 * math.sin(t * 2.6)
    else:  # hold scroll
        ang = 28 + 4 * math.sin(t * 2.2)
    gx, gy = _draw_arm(d, cx + 64, cy + 5, 92, ang, 26, kurta, skin)
    if gesture == "hold":
        d.rounded_rectangle([gx - 11, gy - 36, gx + 17, gy + 28], 8, fill=(240, 228, 200))
        d.ellipse([gx - 11, gy - 43, gx + 17, gy - 28], fill=(215, 195, 160))
        d.ellipse([gx - 4, gy - 39, gx + 10, gy - 32], fill=(190, 168, 130))
        d.line([gx - 11, gy - 2, gx + 17, gy - 2], fill=(170, 60, 55), width=5)
    # head: tilt, blink, lip-sync mouth
    tilt = 4 * math.sin(t * 2.2)
    hx0, hy0 = cx + tilt, cy - 92
    d.ellipse([hx0 - 62, hy0 - 6, hx0 - 50, hy0 + 12], fill=skin)  # ears
    d.ellipse([hx0 + 50, hy0 - 6, hx0 + 62, hy0 + 12], fill=skin)
    d.ellipse([hx0 - 56, hy0 - 56, hx0 + 56, hy0 + 56], fill=skin)
    for i in range(9):  # curly hair, fuller arc
        a = math.radians(168 + i * 23)
        d.ellipse([hx0 + 46 * math.cos(a) - 19, hy0 + 46 * math.sin(a) - 22,
                   hx0 + 46 * math.cos(a) + 19, hy0 + 46 * math.sin(a) + 15], fill=hair)
    d.line([hx0, hy0 + 4, hx0 - 3, hy0 + 15], fill=(205, 155, 115), width=3)  # nose
    blink = (t % 2.9) < 0.12
    for ex in (-21, 21):
        if blink:
            d.line([hx0 + ex - 11, hy0 - 1, hx0 + ex + 11, hy0 - 1], fill=(30, 30, 30), width=4)
        else:
            d.ellipse([hx0 + ex - 10, hy0 - 11, hx0 + ex + 10, hy0 + 7], fill=(255, 255, 255))
            d.ellipse([hx0 + ex - 5, hy0 - 6, hx0 + ex + 5, hy0 + 2], fill=(30, 30, 30))
        d.arc([hx0 + ex - 13, hy0 - 21, hx0 + ex + 13, hy0 - 5], 200, 330, fill=(50, 35, 25), width=3)
    mo = 3 + mouth * 24
    d.ellipse([hx0 - 14, hy0 + 24, hx0 + 14, hy0 + 24 + mo], fill=(125, 55, 45))
    d.ellipse([hx0 - 42, hy0 + 16, hx0 - 24, hy0 + 30], fill=(250, 175, 150))
    d.ellipse([hx0 + 24, hy0 + 16, hx0 + 42, hy0 + 30], fill=(250, 175, 150))

def load_parts_rig(cfg):
    """Production rig: FLUX part sheets from the Character Bible.
    characters/rig_parts/<pack_id>/parts.json:
    {"body": "body.png", "head": "head.png", "arm_l": "arm_l.png", "arm_r": "arm_r.png",
     "mouths": ["mouth_closed.png", "mouth_small.png", "mouth_open.png"],
     "eyes_open": "eyes_open.png", "eyes_closed": "eyes_closed.png",
     "pivots": {"neck": [x, y], "shoulder_l": [x, y], "shoulder_r": [x, y]}, "scale": 1.0}
    Part images are RGBA layers on one shared canvas; pivots are canvas coords.
    Returns None when no parts exist yet (parametric fallback runs)."""
    pack_id = cfg["character_pack"].get("id", "")
    spec_path = pack_path(os.path.join(cfg["motion"].get("rig", {}).get("parts_dir", "characters/rig_parts"),
                                       pack_id, "parts.json"))
    if not os.path.exists(spec_path):
        return None
    from PIL import Image
    spec = json.load(open(spec_path))
    base = os.path.dirname(spec_path)
    parts = {}
    for k, v in spec.items():
        if isinstance(v, str) and v.endswith(".png"):
            parts[k] = Image.open(os.path.join(base, v)).convert("RGBA")
    parts["mouths"] = [Image.open(os.path.join(base, m)).convert("RGBA") for m in spec.get("mouths", [])]
    return {"spec": spec, "parts": parts}

def _paste_rotated(canvas, layer, pivot, angle_deg, bob=0):
    """Rotate a part layer around its pivot and composite onto canvas."""
    if angle_deg:
        layer = layer.rotate(angle_deg, resample=2, center=pivot)
    canvas.alpha_composite(layer, (0, bob))

def draw_parts_rig(canvas, rig, cx, cy, t, mouth, gesture):
    from PIL import Image
    spec, parts = rig["spec"], rig["parts"]
    scale = spec.get("scale", 1.0)
    bob = int(5 * math.sin(t * 2.2))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    piv = spec.get("pivots", {})
    arm_ang = {"point": -18, "wave": -38 + 18 * math.sin(t * 7), "present": -12, "hold": 6}.get(gesture, 0)
    if "arm_l" in parts:
        _paste_rotated(layer, parts["arm_l"], piv.get("shoulder_l"), 4 * math.sin(t * 2.2), bob)
    if "body" in parts:
        layer.alpha_composite(parts["body"], (0, bob))
    if "arm_r" in parts:
        _paste_rotated(layer, parts["arm_r"], piv.get("shoulder_r"), arm_ang, bob)
    head_bob = bob + int(2 * math.sin(t * 2.2 + 0.6))
    if "head" in parts:
        _paste_rotated(layer, parts["head"], piv.get("neck"), 3 * math.sin(t * 2.2), head_bob)
    eyes = parts.get("eyes_closed" if (t % 2.9) < 0.12 else "eyes_open")
    if eyes is not None:
        layer.alpha_composite(eyes, (0, head_bob))
    if parts.get("mouths"):
        idx = 0 if mouth < 0.25 else (1 if mouth < 0.65 else len(parts["mouths"]) - 1)
        layer.alpha_composite(parts["mouths"][min(idx, len(parts["mouths"]) - 1)], (0, head_bob))
    if scale != 1.0:
        layer = layer.resize((int(layer.width * scale), int(layer.height * scale)), Image.LANCZOS)
    canvas.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))

def render_rig(script, frames, voice_wav, cfg, out_path, title):
    """Tier R standard: articulated rig animation + living backgrounds + lip sync.
    Kahani layout: story panel with parallax/glow/particles + narrator rig overlay.
    Comedy layout: full-scene rig duo on a set (parametric fallback puppets)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    W, H, FPS = cfg["output"]["width"], cfg["output"]["height"], cfg["output"]["fps"]
    F_TITLE, F_CAP, F_TAG, F_MOVE = _rig_font(40), _rig_font(37), _rig_font(24), _rig_font(26)
    amp = _voice_envelope(voice_wav)
    dur_v = audio_duration(voice_wav)
    dur = dur_v + 1.4
    scenes = script["scenes"]
    total_chars = sum(len(s["caption"]) for s in scenes) or 1
    bounds, acc = [], 0.0
    for s in scenes:
        bounds.append((acc, acc + dur_v * len(s["caption"]) / total_chars)); acc = bounds[-1][1]
    gestures = cfg["motion"].get("rig", {}).get("gestures", ["point", "present", "wave", "hold"])
    rig = load_parts_rig(cfg)
    lane = cfg.get("lane", "kahani")
    workdir = os.path.dirname(out_path)
    mpath = os.path.join(workdir, "music.wav")
    sr = 22050
    t_arr = np.arange(int(sr * dur)) / sr
    sig = np.zeros_like(t_arr)
    for i, n in enumerate([1, 1.25, 1.5, 2, 1.5, 1.25] * 8):
        m = (t_arr >= i * 0.42) & (t_arr < (i + 1) * 0.42)
        sig[m] += 0.10 * np.sin(2 * np.pi * 208 * n * t_arr[m]) * np.exp(-3 * (t_arr[m] - i * 0.42))
    sig += 0.04 * np.sin(2 * np.pi * 104 * t_arr)
    with wave.open(mpath, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(sig, -1, 1) * 32767).astype(np.int16).tobytes())

    def cover(img, scale=1.0, dx=0, dy=0):
        s = max(W / img.width, H / img.height) * scale
        r = img.resize((int(img.width * s) + 2, int(img.height * s) + 2), Image.LANCZOS)
        x = max(0, min((r.width - W) // 2 + dx, r.width - W))
        y = max(0, min((r.height - H) // 2 + dy, r.height - H))
        return r.crop((x, y, x + W, y + H))

    def living_panel(img, tt, p):
        """Story art with parallax drift, breathing scale, glow pulse, sparkles."""
        dx = int(14 * math.sin(tt * 0.55))
        dy = int(8 * math.cos(tt * 0.4))
        scale = 1.06 + 0.03 * p + 0.008 * math.sin(tt * 1.1)
        if img.width / img.height < 1.1:
            frame = cover(img, scale, dx, dy)
        else:
            frame = ImageEnhance.Brightness(cover(img, 1.3).filter(ImageFilter.GaussianBlur(22))).enhance(0.5)
            fw = int(W * scale); fh = int(fw * img.height / img.width)
            frame.paste(img.resize((fw, fh), Image.LANCZOS), ((W - fw) // 2 + dx, (H - fh) // 2 + dy - 90))
        frame = ImageEnhance.Color(frame).enhance(1.06)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gr = int(240 + 30 * math.sin(tt * 1.7))
        gd.ellipse([W // 2 - gr, 420 - gr // 2, W // 2 + gr, 420 + gr // 2], fill=(255, 200, 110, 26))
        frame = Image.alpha_composite(frame.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(60))).convert("RGB")
        d = ImageDraw.Draw(frame, "RGBA")
        for i in range(14):
            x = (i * 173 - int(tt * 60) * (i % 3 + 1)) % W
            y = (i * 211 + int(tt * 48)) % H
            r = 3 + 2 * math.sin(tt * 3 + i)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 218, 140))
        return frame

    def draw_caption(d, text, y=1015):
        words = text.split(); lines, cur = [], ""
        for wd in words:
            if len(cur) + len(wd) < 25: cur = (cur + " " + wd).strip()
            else: lines.append(cur); cur = wd
        if cur: lines.append(cur)
        th = len(lines) * 47 + 22
        d.rounded_rectangle([34, y, W - 34, y + th], 22, fill=(10, 10, 16, 235))
        for i, ln in enumerate(lines):
            tw = d.textlength(ln, font=F_CAP)
            d.text(((W - tw) / 2, y + 11 + i * 47), ln, font=F_CAP, fill=(255, 255, 255))

    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice_wav, "-i", mpath,
        "-filter_complex", "[1:a]volume=1.0[v];[2:a]volume=0.45[m];[v][m]amix=inputs=2:duration=longest[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-aspect", "9:16",
        "-c:a", "aac", "-shortest", out_path], stdin=subprocess.PIPE)
    for f in range(int(dur * FPS)):
        tt = f / FPS
        si = min(len(scenes) - 1, next((i for i, (a, b) in enumerate(bounds) if a <= tt < b), len(scenes) - 1))
        a, b = bounds[si]
        p = max(0.0, min(1.0, (tt - a) / max(0.01, b - a))) if tt < dur_v else 1.0
        mouth = min(1.0, amp(tt) * 6) if tt < dur_v else 0.0
        gesture = gestures[si % len(gestures)] if tt < dur_v else "wave"
        frame = living_panel(frames[si], tt, p).convert("RGBA")
        d = ImageDraw.Draw(frame, "RGBA")
        if lane == "kahani":
            if rig:
                draw_parts_rig(frame, rig, 545, 800, tt, mouth, gesture)
            else:
                _draw_narrator(d, 545, 800, tt, mouth, gesture)
            lab = "/Rig • " + gesture
        else:
            lab = "/Rig"
        tw = d.textlength(title, font=F_TITLE)
        d.rounded_rectangle([(W - tw) / 2 - 20, 40, (W + tw) / 2 + 20, 112], 30, fill=(150, 60, 30, 238))
        d.text(((W - tw) / 2, 54), title, font=F_TITLE, fill=(255, 255, 255))
        lw = d.textlength(lab, font=F_MOVE)
        d.rounded_rectangle([28, 128, 28 + lw + 28, 172], 20, fill=(255, 205, 40, 240))
        d.text((42, 136), lab, font=F_MOVE, fill=(20, 20, 20))
        draw_caption(d, script.get("end_card", "FOLLOW FOR MORE") if tt >= dur_v + 0.2 else scenes[si]["caption"])
        tag = "LOCAL VIDEO ENGINE • TIER R"
        tw2 = d.textlength(tag, font=F_TAG)
        d.text(((W - tw2) / 2, H - 50), tag, font=F_TAG, fill=(255, 255, 255))
        proc.stdin.write(frame.convert("RGB").tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg rig render failed")
    return out_path

# ---------------------------------------------------------------- QC
def qc_video(path, cfg):
    checks = {}
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height", "-show_entries", "format=duration",
                            "-of", "json", path], capture_output=True, text=True)
    try:
        data = json.loads(probe.stdout)
        st = data["streams"][0]
        checks["resolution"] = (st["width"] == cfg["output"]["width"] and st["height"] == cfg["output"]["height"])
        dur = float(data["format"]["duration"])
        checks["duration"] = cfg["qc"]["min_duration_s"] <= dur <= cfg["qc"]["max_duration_s"]
        checks["duration_s"] = round(dur, 2)
    except Exception as e:
        checks["probe_error"] = str(e)
        checks["resolution"] = checks["duration"] = False
    vol = subprocess.run(["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True)
    mean = None
    for line in vol.stderr.splitlines():
        if "mean_volume" in line:
            mean = float(line.split(":")[1].strip().split(" ")[0])
    checks["audio_mean_db"] = mean
    checks["audio"] = mean is not None and mean > -45
    checks["vision"] = "skipped-proof"  # production: local VL model compares frames to the character sheet
    checks["pass"] = bool(checks.get("resolution") and checks.get("duration") and checks.get("audio"))
    return checks

# ---------------------------------------------------------------- pipeline
def template_hash(cfg):
    core = {k: cfg[k] for k in ("character_pack", "voice", "language", "motion", "output", "lane") if k in cfg}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]

def _require_deps():
    missing = []
    for mod, pkg in (("PIL", "pillow"), ("numpy", "numpy")):
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    if missing:
        raise RuntimeError(
            "Missing Python packages: " + ", ".join(missing) + ". Fix: activate the venv, then run "
            "`pip install -r requirements.txt` (or with uv: `uv pip install pillow numpy`).")

def run_story(story, cfg, outdir, title=None):
    _require_deps()
    os.makedirs(outdir, exist_ok=True)
    workdir = os.path.join(outdir, "_work_" + story["id"])
    os.makedirs(workdir, exist_ok=True)
    t0 = time.time()
    script, brain_label = make_script(story, cfg)
    voice_wav, voice_label = synth_voice(script, cfg, workdir)
    frames, kf_label = make_keyframes(script, cfg, workdir)
    title = title or (cfg["output"].get("title_prefix", "") + " • " + story["id"].replace("K0", "DIN ").replace("K", "DIN "))
    out_path = os.path.join(outdir, story["id"] + ".mp4")
    if cfg["motion"].get("tier", "R") == "R":
        render_rig(script, frames, voice_wav, cfg, out_path, title.strip(" •"))
    else:
        render_tier_r(script, frames, voice_wav, cfg, out_path, title.strip(" •"))
    qc = qc_video(out_path, cfg)
    manifest = {
        "story_id": story["id"], "title": script.get("title"), "brain": brain_label,
        "voice": voice_label, "keyframes": kf_label, "tier": cfg["motion"]["tier"],
        "template_hash": template_hash(cfg), "script": script, "qc": qc,
        "render_seconds": round(time.time() - t0, 1), "output": out_path,
    }
    with open(os.path.join(outdir, story["id"] + ".manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    return manifest

if __name__ == "__main__":
    print("engine.py is a library; use make_reel.py or queue.py")
