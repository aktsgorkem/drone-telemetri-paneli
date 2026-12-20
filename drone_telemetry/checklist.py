"""Pre-flight checklist: asks each item one by one and saves the result to a dated JSON file."""
import json
from datetime import datetime

ITEMS = [
    ("Rules", "Is the area cleared for flying? (no-fly zone map / airport proximity checked)"),
    ("Rules", "Drone registration and pilot licence with me and still valid"),
    ("Weather", "Wind below the drone's limit, no rain, good visibility"),
    ("Airframe", "Propellers free of cracks or chips and firmly attached"),
    ("Airframe", "No damage to the body, arms or landing gear"),
    ("Power", "Flight battery and controller battery charged, battery not swollen"),
    ("System", "Compass (IMU) calibration not needed / done"),
    ("System", "GPS locked, at least 8 satellites, home point recorded"),
    ("System", "Return-to-home (RTH) altitude set above the tallest obstacle"),
    ("System", "Memory card inserted with free space"),
    ("Surroundings", "Takeoff area clear of people and obstacles"),
]


def run(save_path=None, answers=None):
    """If answers is given, no questions are asked (for tests). All 'y' means ready to fly."""
    result = {"date": datetime.now().isoformat(timespec="seconds"), "items": []}
    print("PRE-FLIGHT CHECKLIST  (y = yes, n = no)\n")
    for i, (group, item) in enumerate(ITEMS):
        if answers is not None:
            a = answers[i]
        else:
            a = ""
            while a not in ("y", "n"):
                a = input(f"[{group}] {item}? ").strip().lower()[:1]
        result["items"].append({"group": group, "item": item, "ok": a == "y"})
    missing = [m for m in result["items"] if not m["ok"]]
    result["ready_to_fly"] = not missing
    print()
    if missing:
        print("DON'T FLY. Items not done:")
        for m in missing:
            print("  -", m["item"])
    else:
        print("All items done. Have a good flight!")
    if save_path:
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Saved: {save_path}")
    return result
