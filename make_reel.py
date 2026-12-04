#!/usr/bin/env python3
"""Make ONE reel from the story bank. Used for the approval prototype.

Usage:
  python3 make_reel.py --story K001
  python3 make_reel.py --story K001 --voice-file voice-auditions/V2-wise-narrator.mp3
  python3 make_reel.py --story C001 --bank stories/comedy_bank.json
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--bank", default="stories/kahani_bank.json")
    ap.add_argument("--config", default=None)
    ap.add_argument("--voice-file", default=None, help="pre-rendered narration file (proof mode)")
    ap.add_argument("--outdir", default="output")
    args = ap.parse_args()

    cfg = engine.load_config(args.config)
    if args.voice_file:
        cfg["voice"]["engine"] = "file"
        cfg["voice"]["file"] = args.voice_file
    bank = json.load(open(engine.pack_path(args.bank)))
    story = next((s for s in bank if s["id"] == args.story), None)
    if not story:
        raise SystemExit(f"Story {args.story} not found in {args.bank}")
    manifest = engine.run_story(story, cfg, engine.pack_path(args.outdir))
    print(json.dumps({k: manifest[k] for k in ("story_id", "brain", "voice", "keyframes", "qc", "render_seconds", "output")}, indent=2))
    if not manifest["qc"]["pass"]:
        raise SystemExit("QC FAILED — see manifest")

if __name__ == "__main__":
    main()
