#!/usr/bin/env python3
"""Tier R rig-animation proof: parametric puppets with articulated arms/head,
blinking, bounce dance, and mouth shapes driven by the voice waveform.
Proves the rig layer animates characters, not just the camera."""
import math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PACK = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 720, 1280, 24
VOICE = os.path.join(PACK, "voice-auditions/V5-comedy-creator.mp3")
OUT = os.path.join(PACK, "output/rig-animation-proof.mp4")

def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

F_TITLE, F_CAP, F_TAG = font(38), font(36), font(24)

# voice amplitude envelope for lip sync
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", VOICE, "-ar", "22050", "-ac", "1", "/tmp/rig_voice.wav"], check=True)
with wave.open("/tmp/rig_voice.wav") as wf:
    sr = wf.getframerate()
    raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(float) / 32768
dur = len(raw) / sr + 1.2
def amp(t):
    i = int(t * sr)
    seg = raw[max(0, i - 600): i + 600]
    return float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0

def rr(d, box, r, **kw):
    d.rounded_rectangle(box, r, **kw)

def draw_arm(d, x, y, length, angle_deg, width, color, hand_color):
    a = math.radians(angle_deg)
    x2, y2 = x + length * math.cos(a), y + length * math.sin(a)
    d.line([x, y, x2, y2], fill=color, width=width)
    d.ellipse([x2 - width // 2, y2 - width // 2, x2 + width // 2, y2 + width // 2], fill=color)
    d.ellipse([x2 - 13, y2 - 13, x2 + 13, y2 + 13], fill=hand_color)
    return x2, y2

def draw_boy(d, cx, cy, t, mouth):
    bob = int(10 * abs(math.sin(t * 3.2)))
    cy -= bob
    skin, hoodie, pants, hair = (245, 200, 160), (240, 120, 40), (50, 50, 60), (70, 45, 30)
    # legs (dance steps)
    step = 26 * math.sin(t * 3.2)
    d.line([cx - 26, cy + 150, cx - 26 - step, cy + 250], fill=pants, width=30)
    d.line([cx + 26, cy + 150, cx + 26 + step, cy + 250], fill=pants, width=30)
    # body
    rr(d, [cx - 78, cy - 20, cx + 78, cy + 165], 36, fill=hoodie)
    rr(d, [cx - 40, cy + 100, cx + 40, cy + 150], 14, fill=(215, 100, 30))
    # arms: left waves up, right holds chai
    draw_arm(d, cx - 70, cy + 10, 105, -120 + 28 * math.sin(t * 6.4), 30, hoodie, skin)
    hx, hy = draw_arm(d, cx + 70, cy + 10, 95, -38 + 10 * math.sin(t * 3.2), 30, hoodie, skin)
    # chai cup + steam
    rr(d, [hx - 16, hy - 26, hx + 16, hy + 6], 6, fill=(250, 245, 235))
    rr(d, [hx - 16, hy - 26, hx + 16, hy - 16], 6, fill=(180, 120, 70))
    for i in range(2):
        sx = hx - 7 + i * 14 + 4 * math.sin(t * 5 + i)
        d.arc([sx - 8, hy - 52 - 6 * math.sin(t * 4 + i), sx + 8, hy - 28], 200, 340, fill=(200, 200, 200), width=3)
    # head with tilt
    tilt = 5 * math.sin(t * 3.2)
    hx0, hy0 = cx + tilt, cy - 95
    d.ellipse([hx0 - 62, hy0 - 62, hx0 + 62, hy0 + 62], fill=skin)
    d.pieslice([hx0 - 64, hy0 - 72, hx0 + 64, hy0 + 20], 180, 360, fill=hair)
    blink = (t % 2.7) < 0.12
    for ex in (-24, 24):
        if blink:
            d.line([hx0 + ex - 12, hy0 - 2, hx0 + ex + 12, hy0 - 2], fill=(30, 30, 30), width=4)
        else:
            d.ellipse([hx0 + ex - 11, hy0 - 13, hx0 + ex + 11, hy0 + 9], fill=(255, 255, 255))
            d.ellipse([hx0 + ex - 5, hy0 - 7, hx0 + ex + 5, hy0 + 3], fill=(30, 30, 30))
        d.ellipse([hx0 + ex - 19, hy0 - 21, hx0 + ex + 19, hy0 + 17], outline=(30, 30, 30), width=4)  # glasses
    d.line([hx0 - 5, hy0 - 4, hx0 + 5, hy0 - 4], fill=(30, 30, 30), width=4)
    mo = 4 + mouth * 26
    d.ellipse([hx0 - 16, hy0 + 26, hx0 + 16, hy0 + 26 + mo], fill=(120, 50, 40))
    d.ellipse([hx0 - 46, hy0 + 18, hx0 - 26, hy0 + 34], fill=(250, 170, 150))
    d.ellipse([hx0 + 26, hy0 + 18, hx0 + 46, hy0 + 34], fill=(250, 170, 150))

def draw_girl(d, cx, cy, t, mouth):
    bob = int(10 * abs(math.sin(t * 3.2 + 1.5)))
    cy -= bob
    skin, top, pants, hair = (250, 210, 175), (45, 150, 85), (45, 60, 95), (110, 70, 40)
    step = 26 * math.sin(t * 3.2 + 1.5)
    d.line([cx - 24, cy + 150, cx - 24 + step, cy + 250], fill=pants, width=28)
    d.line([cx + 24, cy + 150, cx + 24 - step, cy + 250], fill=pants, width=28)
    rr(d, [cx - 72, cy - 20, cx + 72, cy + 165], 34, fill=top)
    draw_arm(d, cx + 64, cy + 10, 100, -60 + 28 * math.sin(t * 6.4 + 1.5), 28, top, skin)
    hx, hy = draw_arm(d, cx - 64, cy + 10, 92, 180 + 38 + 10 * math.sin(t * 3.2 + 1.5), 28, top, skin)
    rr(d, [hx - 16, hy - 26, hx + 16, hy + 6], 6, fill=(250, 245, 235))
    rr(d, [hx - 16, hy - 26, hx + 16, hy - 16], 6, fill=(180, 120, 70))
    tilt = 5 * math.sin(t * 3.2 + 1.5)
    hx0, hy0 = cx + tilt, cy - 95
    d.ellipse([hx0 - 60, hy0 - 60, hx0 + 60, hy0 + 60], fill=skin)
    d.pieslice([hx0 - 62, hy0 - 70, hx0 + 62, hy0 + 26], 180, 360, fill=hair)
    d.ellipse([hx0 + 18, hy0 - 92, hx0 + 58, hy0 - 52], fill=hair)  # bun
    blink = (t % 3.1) < 0.12
    for ex in (-22, 22):
        if blink:
            d.line([hx0 + ex - 11, hy0 - 2, hx0 + ex + 11, hy0 - 2], fill=(30, 30, 30), width=4)
        else:
            d.ellipse([hx0 + ex - 10, hy0 - 12, hx0 + ex + 10, hy0 + 8], fill=(255, 255, 255))
            d.ellipse([hx0 + ex - 5, hy0 - 6, hx0 + ex + 5, hy0 + 2], fill=(30, 30, 30))
        d.arc([hx0 + ex - 13, hy0 - 22, hx0 + ex + 13, hy0 - 6], 200, 330, fill=(60, 40, 25), width=3)
    mo = 4 + mouth * 24
    d.ellipse([hx0 - 15, hy0 + 26, hx0 + 15, hy0 + 26 + mo], fill=(140, 60, 50))
    d.ellipse([hx0 - 44, hy0 + 18, hx0 - 25, hy0 + 33], fill=(250, 170, 150))
    d.ellipse([hx0 + 25, hy0 + 18, hx0 + 44, hy0 + 33], fill=(250, 170, 150))

CAPS = [(0, "POV: Monday, 9 AM."), (2.6, "The laptop opens itself."), (5.0, "One spreadsheet, four thousand rows."),
        (8.4, "Chai break, somehow we survived."), (11.0, "Same time tomorrow? Obviously.")]

proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", VOICE,
    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-aspect", "9:16",
    "-c:a", "aac", "-shortest", OUT], stdin=subprocess.PIPE)

for f in range(int(dur * FPS)):
    t = f / FPS
    img = Image.new("RGB", (W, H), (245, 238, 225))
    d = ImageDraw.Draw(img, "RGBA")
    # apartment: wall, floor, window light, plant sway, picture frames
    d.rectangle([0, 0, W, 880], fill=(235, 242, 240))
    d.rectangle([0, 880, W, H], fill=(205, 165, 120))
    d.rectangle([70, 180, 250, 430], fill=(200, 225, 240), outline=(120, 90, 60), width=8)
    d.ellipse([120, 220, 180, 280], fill=(255, 220, 120))
    sway = 6 * math.sin(t * 1.8)
    d.rectangle([600, 640, 650, 690], fill=(190, 110, 70))
    for i in range(5):
        d.line([625, 645, 625 + sway + (i - 2) * 16, 585 - abs(i - 2) * 8], fill=(70, 150, 80), width=6)
    rr(d, [470, 200, 640, 320], 10, fill=(250, 250, 250), outline=(120, 90, 60), width=5)
    d.ellipse([510, 230, 570, 290], fill=(240, 170, 90))
    d.polygon([(545, 300), (585, 245), (620, 300)], fill=(110, 160, 190))
    # rug
    d.ellipse([60, 1010, 660, 1130], fill=(200, 90, 80))
    d.ellipse([110, 1030, 610, 1110], fill=(220, 130, 110))
    m = min(1.0, amp(t) * 6)
    draw_boy(d, 215, 700, t, m)
    draw_girl(d, 505, 700, t, m * 0.8)
    # title + caption
    title = "RIG ANIMATION PROOF"
    tw = d.textlength(title, font=F_TITLE)
    rr(d, [(W - tw) / 2 - 20, 40, (W + tw) / 2 + 20, 110], 28, fill=(150, 60, 30, 238))
    d.text(((W - tw) / 2, 54), title, font=F_TITLE, fill=(255, 255, 255))
    cap = next((c for s, c in reversed(CAPS) if t >= s), CAPS[0][1])
    cw = d.textlength(cap, font=F_CAP)
    if cw > W - 110:
        words, lines, cur = cap.split(), [], ""
        for wd in words:
            if len(cur) + len(wd) < 26: cur = (cur + " " + wd).strip()
            else: lines.append(cur); cur = wd
        lines.append(cur)
    else:
        lines = [cap]
    th = len(lines) * 46 + 22
    rr(d, [34, 1135, W - 34, 1135 + th], 20, fill=(10, 10, 16, 235))
    for i, ln in enumerate(lines):
        lw = d.textlength(ln, font=F_CAP)
        d.text(((W - lw) / 2, 1146 + i * 46), ln, font=F_CAP, fill=(255, 255, 255))
    tag = "LOCAL VIDEO ENGINE • TIER R RIG"
    tw2 = d.textlength(tag, font=F_TAG)
    d.text(((W - tw2) / 2, H - 44), tag, font=F_TAG, fill=(255, 255, 255))
    proc.stdin.write(img.tobytes())
proc.stdin.close(); proc.wait()
print("done", OUT, proc.returncode)
