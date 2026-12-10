"""Export the FastAPI OpenAPI schema to openapi.json without running a server."""

from __future__ import annotations

import json
from pathlib import Path

from main import app

OUTPUT_PATH = Path(__file__).resolve().parent / "openapi.json"


def export_openapi(output_path: Path = OUTPUT_PATH) -> Path:
    """Serialize app.openapi() to formatted JSON and write it to output_path."""
    schema = app.openapi()
    output_path.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
    return output_path


if __name__ == "__main__":
    written_path = export_openapi()
    print(f"Exported OpenAPI schema to {written_path}")
