import json

from Modules.config import (
    DEFAULT_SENSORS,
    PERCENT_UNIT,
    SENSORS_FILE,
    TEMPERATURE_UNIT,
)


def read_sensors():
    if not SENSORS_FILE.exists():
        SENSORS_FILE.parent.mkdir(exist_ok=True)
        with open(SENSORS_FILE, "w", encoding="utf-8") as file:
            json.dump(DEFAULT_SENSORS, file, indent=2)
        return dict(DEFAULT_SENSORS)

    with open(SENSORS_FILE, encoding="utf-8") as file:
        try:
            data = json.load(file)
        except json.JSONDecodeError:
            return dict(DEFAULT_SENSORS)

    for key in DEFAULT_SENSORS:
        if key not in data:
            data[key] = DEFAULT_SENSORS[key]

    return data


def add_units(data):
    result = {}
    result["watered"] = data["watered"]
    result["temperature"] = str(data["temperature"]) + TEMPERATURE_UNIT
    result["humidity"] = str(data["humidity"]) + PERCENT_UNIT
    result["light"] = str(data["light"]) + PERCENT_UNIT
    return result
