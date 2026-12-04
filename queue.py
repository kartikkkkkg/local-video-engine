#!/usr/bin/env python3
"""Batch queue: approve ONE prototype, then create hundreds.

Flow:
  1. python3 make_reel.py --story K001          # approval prototype
  2. Kartik watches it. If voice/characters/style are right:
  3. python3 queue.py approve --story K001      # locks the template (hash recorded)
  4. python3 queue.py run --batch 100           # renders K002..K101, QC-gated, resumable
  5. python3 queue.py status                    # done / rejected / failed digest

Batch refuses to run without an approval whose template hash matches the
current config — changing voice or characters after approval requires a new
prototype approval. That is the point: Kartik approves once, the system
cannot drift.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine

STATE = engine.pack_path("output/queue_state.json")
APPROVAL = engine.pack_path("output/approval.json")

def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"items": {}}

def save_state(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(state, open(STATE, "w"), indent=2)

def cmd_approve(args):
    cfg = engine.load_config()
    manifest_path = engine.pack_path(f"output/{args.story}.manifest.json")
    if not os.path.exists(manifest_path):
        raise SystemExit(f"No prototype manifest for {args.story}. Run make_reel.py first.")
    manifest = json.load(open(manifest_path))
    if not manifest["qc"]["pass"]:
        raise SystemExit("Prototype failed QC; fix and re-render before approving.")
    approval = {
        "approved_story": args.story,
        "template_hash": engine.template_hash(cfg),
        "approved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": "Kartik approved this prototype. Voice, characters, style, captions and moves are locked to this template hash.",
    }
    json.dump(approval, open(APPROVAL, "w"), indent=2)
    print("APPROVED. Template locked:", approval["template_hash"])
    print("Batch can now run: python3 queue.py run --batch 100")

def cmd_run(args):
    cfg = engine.load_config()
    if cfg["batch"].get("require_prototype_approval", True):
        if not os.path.exists(APPROVAL):
            raise SystemExit("No prototype approval found. Make one reel, get Kartik's approval, run: queue.py approve --story <id>")
        approval = json.load(open(APPROVAL))
        if approval["template_hash"] != engine.template_hash(cfg):
            raise SystemExit("Config changed since approval (voice/characters/style differ). "
                             "Make a new prototype and approve again — batch will not drift from the approved template.")
    bank = json.load(open(engine.pack_path(args.bank)))
    state = load_state()
    todo = [s for s in bank if state["items"].get(s["id"], {}).get("status") != "done"][: args.batch]
    print(f"Batch: {len(todo)} stories queued (bank: {args.bank})")
    for story in todo:
        sid = story["id"]
        item = state["items"].get(sid, {"attempts": 0})
        item["attempts"] += 1
        item["status"] = "rendering"
        state["items"][sid] = item; save_state(state)
        try:
            manifest = engine.run_story(story, cfg, engine.pack_path("output"))
            item["status"] = "done" if manifest["qc"]["pass"] else "rejected_qc"
            item["qc"] = manifest["qc"]
            item["render_seconds"] = manifest["render_seconds"]
            print(f"[{sid}] {item['status']} in {manifest['render_seconds']}s")
        except Exception as e:
            item["status"] = "failed"
            item["error"] = str(e)[:400]
            print(f"[{sid}] FAILED: {e}", file=sys.stderr)
            if cfg["batch"].get("retry_failed_once") and item["attempts"] < 2:
                print(f"[{sid}] will retry once on next run")
        state["items"][sid] = item; save_state(state)
    cmd_status(args)

def cmd_status(args):
    state = load_state()
    counts = {}
    for item in state["items"].values():
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    print("Queue status:", json.dumps(counts) if counts else "empty")
    for sid, item in sorted(state["items"].items()):
        if item["status"] in ("failed", "rejected_qc"):
            print(f"  {sid}: {item['status']} — {item.get('error', item.get('qc', ''))}")

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("approve"); a.add_argument("--story", required=True)
    r = sub.add_parser("run"); r.add_argument("--batch", type=int, default=100); r.add_argument("--bank", default="stories/kahani_bank.json")
    sub.add_parser("status")
    args = ap.parse_args()
    {"approve": cmd_approve, "run": cmd_run, "status": cmd_status}[args.cmd](args)

if __name__ == "__main__":
    main()
