import contextlib
import ctypes
import io
import json

from Modules.config import (
    ACTION_UNITS,
    DATA_TEMPLATE_FILE,
    HUMIDITY_MAX,
    HUMIDITY_MIN,
    INSTRUCTIONS_FILE,
    LIGHT_MAX,
    LIGHT_MIN,
    TEMPERATURE_MAX,
    TEMPERATURE_MIN,
)

ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "irrigation": {"type": "boolean"},
        "temperature": {"type": "integer"},
        "humidity": {"type": "integer"},
        "light": {"type": "integer"},
        "replace": {"type": "boolean"},
        "nutrients": {"type": "boolean"},
    },
    "required": ["irrigation", "replace", "nutrients"],
}

LIMITS = {
    "temperature": (TEMPERATURE_MIN, TEMPERATURE_MAX),
    "humidity": (HUMIDITY_MIN, HUMIDITY_MAX),
    "light": (LIGHT_MIN, LIGHT_MAX),
}


def read_file(path):
    with open(path, encoding="utf-8") as file:
        return file.read().strip()


def judge(value, low, high):
    if value < low:
        return "too low"
    if value > high:
        return "too high"
    return "OK"


def build_data(sensors, status, plant_name):
    values = {}
    values["plant"] = plant_name
    values["status"] = status
    values["watered"] = "yes" if sensors["watered"] else "no"

    for key in LIMITS:
        low, high = LIMITS[key]
        values[key] = sensors[key]
        values[key + "_check"] = judge(sensors[key], low, high)

    return read_file(DATA_TEMPLATE_FILE).format(**values)


_QUIET_LOG = None


def silence_llama_logs(llama_cpp):
    # llama.cpp's own log lines go through this callback. Swapping in a do-nothing one keeps them off the screen
    # without verbose=False, because verbose=False makes llama-cpp-python dup2() the real stdout onto NUL while the
    # model loads. The animation thread is writing to that same stdout at that moment, and on Windows the write
    # dies with "OSError: [WinError 1] Incorrect function".
    global _QUIET_LOG
    make_callback = getattr(llama_cpp, "llama_log_callback", None)
    if _QUIET_LOG is not None or make_callback is None:
        return

    def quiet(level, text, user_data):
        return None

    # kept in a global on purpose: if Python garbage-collects the callback while C still points at it, that's a crash
    _QUIET_LOG = make_callback(quiet)
    llama_cpp.llama_log_set(_QUIET_LOG, ctypes.c_void_p(0))


def load_model(model_path):
    import llama_cpp

    silence_llama_logs(llama_cpp)
    # verbose=True only means "don't touch the file descriptors". The few python-side prints it still does go to
    # stderr, which is swapped for a throwaway buffer (a python-level swap, no dup2, nothing the animation can trip on).
    with contextlib.redirect_stderr(io.StringIO()):
        return llama_cpp.Llama(model_path=str(model_path), n_ctx=1024, verbose=True)


def ask_model(model_path, sensors, status, plant_name):
    model = load_model(model_path)
    instructions = read_file(INSTRUCTIONS_FILE)
    data = build_data(sensors, status, plant_name)

    prompt = (
        "<|im_start|>system\n" + instructions + "<|im_end|>\n"
        + "<|im_start|>user\n" + data + "<|im_end|>\n"
        + "<|im_start|>assistant\n"
    )

    response = model.create_completion(
        prompt=prompt,
        temperature=0,
        max_tokens=80,
        stop=["<|im_end|>", "{"],
    )
    raw_summary = response["choices"][0]["text"]
    summary = " ".join(raw_summary.split())

    prompt2 = prompt + raw_summary
    if not prompt2.endswith("\n"):
        prompt2 += "\n"

    response = model.create_completion(
        prompt=prompt2,
        temperature=0,
        max_tokens=150,
        stop=["<|im_end|>", "\n"],
    )
    raw_json = response["choices"][0]["text"]
    answer = json.loads(raw_json)

    raw = {
        "prompt": prompt,
        "summary_raw": raw_summary,
        "json_raw": raw_json,
    }
    return summary, answer, raw


def add_action_units(answer):
    actions = {}
    actions["irrigation"] = answer["irrigation"]

    for key in ACTION_UNITS:
        if key in answer:
            actions[key] = str(answer[key]) + ACTION_UNITS[key]

    actions["replace"] = answer["replace"]
    actions["nutrients"] = answer["nutrients"]

    return actions


def decide_actions(model_path, sensors, status, plant_name):
    try:
        summary, answer, raw = ask_model(model_path, sensors, status, plant_name)
        return add_action_units(answer), summary, raw, None
    except Exception as error:
        # no print on purpose: this runs while the dots are animating and a stray line would trash the screen. The caller shows the error afterwards.
        return None, None, None, str(error)
