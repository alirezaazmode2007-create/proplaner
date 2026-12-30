"""HTTP client for the Pro Planner sync server."""
from __future__ import annotations

import json
import os
import urllib.request
import urllib.error

# Override with env var or edit this constant
API_BASE = os.environ.get("PLANNER_API_BASE", "http://localhost:8000")

AUTH_FILE = os.path.expanduser(
    "~/Library/Application Support/PlannerProfessional/auth.json"
)


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(f"[{status}] {message}")


def _request(
    method: str,
    path: str,
    body: dict | None = None,
    token: str | None = None,
    timeout: int = 10,
) -> dict:
    url = f"{API_BASE}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = json.dumps(body).encode("utf-8") if body else None

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = "خطا"
        try:
            detail = json.loads(e.read().decode("utf-8")).get("detail", detail)
        except Exception:
            pass
        raise ApiError(e.code, detail)
    except urllib.error.URLError as e:
        raise ApiError(0, f"اتصال به سرور ممکن نیست: {e.reason}")


# ── Auth ─────────────────────────────────────────────────────────────────────

def register(email: str, password: str) -> dict:
    """Returns {"token": str, "user": {...}}"""
    result = _request("POST", "/api/auth/register", {"email": email, "password": password})
    save_token(result["token"], email)
    return result


def login(email: str, password: str) -> dict:
    """Returns {"token": str, "user": {...}}"""
    result = _request("POST", "/api/auth/login", {"email": email, "password": password})
    save_token(result["token"], email)
    return result


# ── Data ─────────────────────────────────────────────────────────────────────

def get_data(token: str) -> dict | None:
    """Returns parsed data object or None if user has no remote data."""
    result = _request("GET", "/api/data", token=token)
    raw = result.get("data")
    if raw is None:
        return None
    return json.loads(raw) if isinstance(raw, str) else raw


def put_data(token: str, data_dict: dict) -> dict:
    """Push the full data dict to the server. Returns {"ok": True, ...}."""
    import datetime
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return _request(
        "PUT",
        "/api/data",
        {"data": json.dumps(data_dict, ensure_ascii=False), "updated_at": ts},
        token=token,
    )


# ── Token persistence ───────────────────────────────────────────────────────

def save_token(token: str, email: str = ""):
    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)
    with open(AUTH_FILE, "w", encoding="utf-8") as f:
        json.dump({"token": token, "email": email}, f, ensure_ascii=False)


def load_token() -> tuple[str, str] | None:
    """Returns (token, email) or None."""
    try:
        with open(AUTH_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("token"), data.get("email", "")
    except (OSError, json.JSONDecodeError):
        return None


def clear_token():
    try:
        os.remove(AUTH_FILE)
    except OSError:
        pass


def is_authenticated() -> bool:
    return load_token() is not None
