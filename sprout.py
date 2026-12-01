import argparse
import faulthandler
import json
import traceback
from datetime import datetime
from pathlib import Path

from Modules import ui
from Modules.config import CRASH_FILE, DEFAULT_PHOTO, LOG_FILE, ROOT, SECTOR_MAX
from Modules.models import get_action_model, get_disease_model
from Modules.plant_id import is_valid_id
from Modules.sensors import add_units, read_sensors
from Modules.storage import load_plants, load_settings, save_plants, save_settings


def log(step):
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(datetime.now().strftime("%H:%M:%S") + "  " + step + "\n")


def ask_sectors():
    while True:
        text = input("How many sectors do you have? (1-" + str(SECTOR_MAX) + "): ").strip()
        if text.isdigit() and 1 <= int(text) <= SECTOR_MAX:
            return int(text)
        print("Type a number between 1 and " + str(SECTOR_MAX) + ".")


def ask_id(sectors):
    while True:
        plant_id = input("Plant ID (example PL-A2-3C7): ").strip().upper()
        if is_valid_id(plant_id, sectors):
            return plant_id
        print("Invalid ID, or that sector doesn't exist (you have " + str(sectors) + ").")


def ask_photo():
    while True:
        # drag a file into a Windows terminal and the path comes wrapped in quotes, which open() chokes on
        text = input("Photo path [" + DEFAULT_PHOTO + "]: ").strip().strip('"')
        path = Path(text or DEFAULT_PHOTO)

        # relative paths work from wherever you launched the script; if that misses, look next to sprout.py before giving up
        if not path.is_absolute() and not path.exists():
            path = ROOT / path

        if path.is_file():
            return path
        print("Can't find " + str(path))


def process(plant_id, photo_path, action_model):
    # torch and llama-cpp take seconds just to import. Importing here keeps the logo and prompts instant and lets the dots cover the wait.
    from PIL import Image, ImageOps

    from Modules.actions import decide_actions
    from Modules.diagnosis import diagnose

    log("start " + plant_id + " " + str(photo_path))
    image = Image.open(photo_path)
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")

    log("image loaded, running the disease model")
    plant_name, status = diagnose(image)
    log("disease model done: " + plant_name + " / " + status)
    sensors = read_sensors()
    log("loading SproutNano")
    actions, summary, raw, error = decide_actions(action_model, sensors, status, plant_name)
    log("SproutNano done" + (", error: " + error if error else ""))
    now = datetime.now()

    record = {}
    record["id"] = plant_id
    record["date"] = "D" + str(now.isoweekday()) + "-H" + str(now.hour) + "-M" + str(now.minute)
    record["plant"] = plant_name
    record["status"] = status
    record["data"] = add_units(sensors)
    record["actions"] = actions

    plants = load_plants()
    plants[plant_id] = record
    save_plants(plants)

    return record, summary, raw, error


def main():
    parser = argparse.ArgumentParser(prog="sprout.py")
    parser.add_argument("--select", action="store_true", help="pick the spot on a map instead of typing the ID")
    parser.add_argument("--plain", action="store_true", help="no animation, no thread: errors show up right here")
    parser.add_argument("--raw", action="store_true", help="also print the raw model output")
    args = parser.parse_args()

    LOG_FILE.parent.mkdir(exist_ok=True)
    LOG_FILE.write_text("")
    faulthandler.enable(open(CRASH_FILE, "w"), all_threads=True)

    ui.boot_logo()

    action_model = get_action_model()
    if action_model is None or get_disease_model() is None:
        print("A model could not be downloaded. Stopping.")
        return

    # only asked once. Added a sector later? Edit or delete Output/settings.json.
    settings = load_settings()
    if "sectors" not in settings:
        settings["sectors"] = ask_sectors()
        save_settings(settings)
    sectors = settings["sectors"]

    if args.select:
        plant_id = ui.select_spot(sectors)
        if plant_id is None:
            return
        print("Plant ID: " + plant_id)
    else:
        plant_id = ask_id(sectors)

    photo_path = ask_photo()

    try:
        if args.plain:
            record, summary, raw, error = process(plant_id, photo_path, action_model)
        else:
            record, summary, raw, error = ui.work_animation(lambda: process(plant_id, photo_path, action_model))
    except KeyboardInterrupt:
        raise
    except BaseException as failure:
        text = "".join(traceback.format_exception(failure))
        log("crashed:\n" + text)
        print("Something went wrong:")
        print(text)
        return

    if ui.FANCY:
        ui.emit(ui.CLEAR)

    if error:
        print("The model failed:", error)
        print()

    # the prompt dump is gold when the model says something dumb, but it's a wall of text. Hidden unless you pass --raw.
    if args.raw and raw:
        print("=== RAW MODEL OUTPUT ===")
        print("Prompt:")
        print(raw["prompt"])
        print()
        print("Summary (raw):", repr(raw["summary_raw"]))
        print("JSON (raw):   ", raw["json_raw"])
        print("========================")
        print()

    if summary:
        ui.emit(summary + "\n\n")
    ui.emit(json.dumps(record, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
