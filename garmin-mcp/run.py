"""Zet de add-on-opties om naar omgevingsvariabelen en start garmin-mcp."""

import json
import os

DATA_DIR = os.environ.get("ADDON_DATA_DIR", "/data")


def build_env(options: dict) -> dict:
    env = {
        # /data blijft bewaard bij herstarten en bijwerken.
        "GARMINTOKENS": os.path.join(DATA_DIR, "garminconnect"),
        "GARMINTOKENS_BASE64": os.path.join(DATA_DIR, "garminconnect_base64"),
        "GARMIN_MCP_TRANSPORT": "streamable-http",
        "GARMIN_MCP_HOST": "0.0.0.0",
        "GARMIN_MCP_PORT": "8000",
        # Zonder sessies: anders faalt de eerste aanroep na 30 minuten stilte.
        "GARMIN_MCP_STATELESS_HTTP": "true",
    }
    for option, variable in (
        ("garmin_email", "GARMIN_EMAIL"),
        ("garmin_password", "GARMIN_PASSWORD"),
        ("disabled_tools", "GARMIN_DISABLED_TOOLS"),
    ):
        if options.get(option):
            env[variable] = options[option]
    return env


def main() -> None:
    with open(os.path.join(DATA_DIR, "options.json"), encoding="utf-8") as f:
        os.environ.update(build_env(json.load(f)))
    os.execvp("garmin-mcp", ["garmin-mcp"])


if __name__ == "__main__":
    main()
