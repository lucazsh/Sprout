from Modules.config import (
    ACTION_MODEL_FILE,
    ACTION_MODEL_NAME,
    ACTION_MODEL_REPO,
    DISEASE_MODEL_DIR,
    MODEL_ID,
)

DOWNLOADED_MARK = DISEASE_MODEL_DIR / ".downloaded"


def get_action_model():
    if ACTION_MODEL_FILE.exists():
        return ACTION_MODEL_FILE

    print("Downloading " + ACTION_MODEL_NAME + " from huggingface.co/" + ACTION_MODEL_REPO + "...")
    try:
        from huggingface_hub import hf_hub_download

        hf_hub_download(
            repo_id=ACTION_MODEL_REPO,
            filename=ACTION_MODEL_NAME,
            local_dir=str(ACTION_MODEL_FILE.parent),
        )
    except Exception as error:
        print("Download failed:", error)
        return None

    if not ACTION_MODEL_FILE.exists():
        return None

    return ACTION_MODEL_FILE


def get_disease_model():
    # snapshot_download can die halfway and leave a folder that looks complete. The marker only gets written once it really finished.
    if DOWNLOADED_MARK.exists():
        return DISEASE_MODEL_DIR

    print("Downloading the disease model from huggingface.co/" + MODEL_ID + "...")
    try:
        from huggingface_hub import snapshot_download

        snapshot_download(repo_id=MODEL_ID, local_dir=str(DISEASE_MODEL_DIR))
    except Exception as error:
        print("Download failed:", error)
        return None

    DOWNLOADED_MARK.write_text("ok")
    return DISEASE_MODEL_DIR
