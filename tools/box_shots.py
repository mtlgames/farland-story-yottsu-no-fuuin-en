"""box_shots.py: one proof picture per row of docs/boxes.tsv, taken on the marker disc: work/qa/shots/<name>.png.

    python -X utf8 tools/build.py --markers && python -X utf8 tools/box_shots.py [--only REGEX] [--collect]

Each scene of tools/debug/warp.lua starts from a cold boot. `delay` frames after a text began it is photographed (long
enough for its last letter), and the run goes on for `linger` frames after the scene is reached. The picture is the last
text's, or the end of the run ("final"). --collect only copies pictures from runs that are there.
Slow: about a minute per scene, 9 at a time, if no other project holds the machine's emulator slots.
Look at them beside the original's (work/states/<scene>.png), not alone.
"""
import argparse
import os
import re
import shutil
import sys
from pathlib import Path

from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUNS, SHOTS = ROOT / "work/qa/proof", ROOT / "work/qa/shots"
# picture: scene, delay, linger (None: delay + 60), which
PICTURES = {
    "event_upper": ("ev010", 230, None, "last"),
    "event_lower": ("ev033", 200, 700, "last"),
    "attack": ("bat06_max", 60, None, "last"),
    "battle_scene": ("fight_levelup", 60, None, "last"),
    "battle_map": ("fight_fullheal_map", 60, None, "final"),
    "person": ("menu_trade", 150, None, "last"),
    "class": ("status", 100, None, "last"),
    "class_short": ("menu_weapon", 150, None, "last"),
    "item_name": ("trade_pick", 150, None, "last"),
    "item_list": ("menu_item", 150, None, "last"),
    "item_actions": ("item_pick", 150, None, "last"),
    "item_message": ("item_use", 200, None, "last"),
    "item_refused": ("item_refused", 150, None, "last"),
    "item_description": ("menu_weapon", 150, None, "last"),
    "item_effect": ("shop04_0", 200, None, "last"),
    "sell_question": ("item_sell", 150, None, "last"),
    "gather": ("menu_gather", 100, None, "last"),
    "turn_banner": ("enemy_turn", 40, None, "last"),
    "chest": ("chest_item", 60, None, "last"),
    "chest_gold": ("chest_gold", 60, None, "last"),
    "chest_empty": ("chest_empty", 60, None, "last"),
    "card_checking": ("card_checking", 200, None, "last"),
    "card_missing": ("card_missing", 200, None, "last"),
    "card_damaged": ("card_damaged", 300, None, "last"),
    "card_format": ("card_format", 200, None, "last"),
    "card_formatting": ("card_formatting", 150, None, "last"),
    "card_format_failed": ("card_format_failed", 40, 45, "last"),
    "card_no_file": ("sys_load", 200, None, "last"),
    "card_full": ("card_full", 300, None, "last"),
    "card_no_room": ("card_no_room", 200, None, "last"),
    "card_failed": ("card_failed", 200, None, "last"),
    "card_busy": ("card_failed", 200, None, "last"),
    "card_question": ("save_slot", 200, None, "last"),
    "card_done": ("save_done", 150, None, "last"),
    "save_slot": ("save_list", 200, None, "last"),
    "settings": ("settings", 100, None, "last"),
    "shop": ("shop_buy3", 150, None, "last"),
    "shop_full": ("shop_full", 150, None, "last"),
    "shop_poor": ("shop_poor", 150, None, "last"),
    "shop_question": ("shop_buy2", 200, None, "last"),
    "stage_card": ("card", 100, None, "last"),
    "title_menu": ("title", 100, None, "last"),
    "unit_list": ("unit_list", 100, None, "last"),
    "weapon_actions": ("weapon_pick", 150, None, "last"),
    "weapon_none": ("weapon_none", 150, None, "last"),
    "weapon_refused": ("weapon_refused", 150, None, "last"),
    "trade_refused": ("trade_refused", 200, None, "last"),
    "class_change": ("class_change", 200, None, "last"),
}


def tour(name):
    """Run one scene; 0 = the scene was reached."""
    scene, delay, linger, _ = next(p for p in PICTURES.values() if p[0] == name)
    out = RUNS / scene
    for old in out.glob("*.png") if out.is_dir() else ():
        old.unlink()                        # a picture of an earlier build must not pass for this one's
    out.mkdir(parents=True, exist_ok=True)
    code = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), "build/markers.cue",
                         "--out", str(out), "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'",
                         "--var", f"TEXTSHOT={delay}", "--var", f"LINGER={linger or delay + 60}",
                         "--var", "SCENE_FLAG=0x800E7FF0", "--var", "SCENE_VAL=1", "--frames", "7000"],
                        str(RUNS / f"{scene}.log"), 3600)
    log = out / "log.txt"
    code = code or not (log.is_file() and "SCENE_OK" in log.read_text(encoding="utf-8", errors="replace"))
    print(scene, "FAIL" if code else "ok", flush=True)
    return int(code)


def collect(names):
    """Copy the pictures; returns the names that have none."""
    SHOTS.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in names:
        scene, _, _, which = PICTURES[name]
        shots = sorted((RUNS / scene).glob("text*.png" if which == "last" else "final.png"))
        if shots:
            shutil.copyfile(shots[-1], SHOTS / f"{name}.png")
        else:
            missing.append(name)
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default=".", metavar="REGEX")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--jobs", type=int, default=9)
    a = ap.parse_args()
    os.chdir(ROOT)
    names = [n for n in PICTURES if re.search(a.only, n)]
    failed = []
    if not a.collect:
        RUNS.mkdir(parents=True, exist_ok=True)
        done = pool.run_pool(sorted({PICTURES[n][0] for n in names}), tour, workers=a.jobs)
        failed = [f"{s}: {r}" for s, r in done.items() if r != "ok"]
    failed += [f"{n}: no picture" for n in collect(names)]
    print("\n".join(failed) or f"{len(names)} pictures in {SHOTS.relative_to(ROOT)}")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
