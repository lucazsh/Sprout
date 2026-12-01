import json

from Modules.config import PLANTS_FILE, SETTINGS_FILE


def load_plants():
    if not PLANTS_FILE.exists():
        return {}

    with open(PLANTS_FILE, encoding="utf-8") as file:
        try:
            data = json.load(file)
        except json.JSONDecodeError:
            return {}

    if type(data) == list:
        plants = {}
        for plant in data:
            plants[plant["id"]] = plant
        return plants

    return data


def save_plants(plants):
    PLANTS_FILE.parent.mkdir(exist_ok=True)
    with open(PLANTS_FILE, "w", encoding="utf-8") as file:
        json.dump(plants, file, indent=2, ensure_ascii=False)


def load_settings():
    if not SETTINGS_FILE.exists():
        return {}

    with open(SETTINGS_FILE, encoding="utf-8") as file:
        try:
            return json.load(file)
        except json.JSONDecodeError:
            return {}


def save_settings(settings):
    SETTINGS_FILE.parent.mkdir(exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)
