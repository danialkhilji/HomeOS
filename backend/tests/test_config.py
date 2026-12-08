from pathlib import Path

from app.core.config import Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[2] / ".env.example"


def test_env_example_keys_are_known_settings():
    # Settings rejects unknown keys in a .env file, so a copied .env.example must only use known ones
    keys = {
        line.split("=", 1)[0].strip()
        for line in ENV_EXAMPLE.read_text().splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    }
    assert keys
    assert keys <= set(Settings.model_fields)
