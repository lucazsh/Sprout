from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODEL_ID = "Marconcini/leafscan-convnext-tiny"
UNSURE = 0.05

PLANTS_FILE = ROOT / "Output" / "plants.json"
SETTINGS_FILE = ROOT / "Output" / "settings.json"
LOG_FILE = ROOT / "Output" / "sprout.log"
CRASH_FILE = ROOT / "Output" / "crash.log"
SENSORS_FILE = ROOT / "Resources" / "data.json"
DISEASE_MODEL_DIR = ROOT / "Resources" / "leafscan-convnext-tiny"
ACTION_MODEL_REPO = "lucazsh/SproutNano"
ACTION_MODEL_NAME = "SproutNano.gguf"
ACTION_MODEL_FILE = ROOT / "Resources" / ACTION_MODEL_NAME
INSTRUCTIONS_FILE = ROOT / "Resources" / "instructions.txt"
DATA_TEMPLATE_FILE = ROOT / "Resources" / "plant_data.txt"

DEFAULT_PHOTO = "input.png"

SECTOR_MAX = 9
SECTOR_LETTER = "A"
LEVELS = 5
ROWS = "ABCDEF"
COLUMNS = 9

TEMPERATURE_UNIT = "°C"
PERCENT_UNIT = "%"

ACTION_UNITS = {
    "temperature": TEMPERATURE_UNIT,
    "humidity": PERCENT_UNIT,
    "light": PERCENT_UNIT,
}

DEFAULT_SENSORS = {
    "watered": False,
    "temperature": 22,
    "humidity": 50,
    "light": 60,
}

TEMPERATURE_MIN = 18
TEMPERATURE_MAX = 26

HUMIDITY_MIN = 40
HUMIDITY_MAX = 70

LIGHT_MIN = 50
LIGHT_MAX = 80

PLANT_NAMES = {
    "apple": "Apple (Malus domestica)",
    "blueberry": "Blueberry (Vaccinium corymbosum)",
    "cherry": "Cherry (Prunus avium)",
    "corn": "Corn (Zea mays)",
    "grape": "Grape (Vitis vinifera)",
    "orange": "Orange (Citrus sinensis)",
    "peach": "Peach (Prunus persica)",
    "pepper": "Bell pepper (Capsicum annuum)",
    "potato": "Potato (Solanum tuberosum)",
    "raspberry": "Raspberry (Rubus idaeus)",
    "soybean": "Soybean (Glycine max)",
    "squash": "Squash (Cucurbita pepo)",
    "strawberry": "Strawberry (Fragaria ananassa)",
    "tomato": "Tomato (Solanum lycopersicum)",
}
