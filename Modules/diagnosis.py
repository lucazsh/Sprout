from Modules.config import DISEASE_MODEL_DIR, MODEL_ID, PLANT_NAMES, UNSURE


def get_plant_name(label):
    label = label.lower()
    for key in PLANT_NAMES:
        if key in label:
            return PLANT_NAMES[key]
    return label


def get_status(label, confidence):
    if confidence < UNSURE:
        return "unsure"

    if "healthy" in label.lower():
        return "healthy"

    parts = label.split("___")
    if len(parts) == 2:
        disease = parts[1]
    else:
        disease = label

    disease = disease.replace("_", " ")
    disease = disease.strip()
    disease = disease.lower()
    return disease


def load_predictor():
    from leafscan.predictor import Predictor

    try:
        return Predictor(str(DISEASE_MODEL_DIR))
    except Exception:
        # couldn't confirm leafscan takes a local folder (no docs, no network when this was written). If it chokes, fall back to the hub id; worst case it re-downloads into the HF cache.
        return Predictor(MODEL_ID)


def diagnose(image):
    model = load_predictor()
    prediction = model(image)

    best = prediction.top[0]
    label = str(best[0])
    confidence = float(best[1])

    return get_plant_name(label), get_status(label, confidence)
