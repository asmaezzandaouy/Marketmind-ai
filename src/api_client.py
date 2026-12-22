"""Small client used by the Streamlit UI to call the local FastAPI service."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlparse
import pandas as pd
import requests

API_BASE_URL = os.getenv("MARKETMIND_API_URL", "http://127.0.0.1:8002")


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", date_format="iso"))


def api_is_available() -> bool:
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=0.5)
        return response.ok and response.json().get("service") == "MarketMind AI API"
    except requests.RequestException:
        return False


def ensure_api_running(timeout: float = 10.0) -> bool:
    """Start the local API if the Streamlit launcher did not start it already."""
    if api_is_available():
        return True
    project_root = Path(__file__).resolve().parent.parent
    # Use the project's environment even when Streamlit was opened from a
    # different Python installation (for example, from an IDE button).
    if os.name == "nt":
        project_python = project_root / ".venv" / "Scripts" / "python.exe"
    else:
        project_python = project_root / ".venv" / "bin" / "python"
    python_exe = str(project_python) if project_python.exists() else sys.executable
    address = urlparse(API_BASE_URL)
    host = address.hostname or "127.0.0.1"
    port = address.port or (443 if address.scheme == "https" else 80)
    command = [
        python_exe, "-m", "uvicorn", "api:app",
        "--host", host, "--port", str(port),
    ]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        subprocess.Popen(
            command,
            cwd=project_root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
    except OSError:
        return False
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if api_is_available():
            return True
        time.sleep(0.25)
    return False


def ask_assistant(df: pd.DataFrame, question: str) -> str:
    if not ensure_api_running():
        raise ConnectionError("FastAPI did not start on the local service port.")
    response = requests.post(
        f"{API_BASE_URL}/assistant/ask",
        json={"question": question, "records": _records(df)},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["answer"]


def get_summary(df: pd.DataFrame) -> dict:
    response = requests.post(f"{API_BASE_URL}/analysis/summary", json={"records": _records(df)}, timeout=30)
    response.raise_for_status()
    return response.json()
