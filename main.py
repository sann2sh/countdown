import base64
import hashlib
import hmac
import json
import re
import secrets
from pathlib import Path
from typing import Optional

import bcrypt
from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from config import (
    DATA_DIR,
    EVENTS_FILE,
    PASSWORD_HASH,
    SESSION_COOKIE_NAME,
    TEMPLATES_DIR,
    get_session_secret,
)

app = FastAPI(title="Countdown")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

SESSION_SECRET = get_session_secret()
ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


def ensure_events_file() -> None:
    if not EVENTS_FILE.exists():
        EVENTS_FILE.write_text("[]", encoding="utf-8")


def sanitize_id(raw_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "", raw_id or "")


def get_page_name(user_id: str) -> str:
    name_file = DATA_DIR / f"{user_id}_name.txt"
    if name_file.exists():
        return name_file.read_text(encoding="utf-8")
    return user_id


def sign_session(payload: dict) -> str:
    data = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    sig = hmac.new(SESSION_SECRET, data.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{data}.{sig}"


def verify_session(token: Optional[str]) -> Optional[dict]:
    if not token or "." not in token:
        return None
    data, sig = token.rsplit(".", 1)
    expected_sig = hmac.new(
        SESSION_SECRET, data.encode("ascii"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    try:
        payload = json.loads(base64.urlsafe_b64decode(data.encode("ascii")).decode("utf-8"))
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def is_valid_session(request: Request) -> bool:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    payload = verify_session(token)
    if not payload:
        return False
    return (
        payload.get("logged_in") is True
        and payload.get("auth_hash") == PASSWORD_HASH
    )


def verify_password(plain_password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False
    normalized = stored_hash
    if normalized.startswith("$2y$"):
        normalized = "$2b$" + normalized[4:]
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), normalized.encode("utf-8")
        )
    except ValueError:
        return False


def generate_unique_id(length: int = 6) -> str:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    while True:
        candidate = "".join(secrets.choice(alphabet) for _ in range(length))
        if not (DATA_DIR / f"{candidate}.json").exists():
            return candidate


@app.get("/")
@app.get("/index.html")
async def home(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/api/events")
async def get_events():
    ensure_events_file()
    try:
        data = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
    except Exception:
        data = []
    return JSONResponse(content=data)


@app.post("/api/events")
async def save_events(request: Request):
    if not is_valid_session(request):
        resp = JSONResponse(
            status_code=401,
            content={"status": "error", "message": "Unauthorized access."},
        )
        if SESSION_COOKIE_NAME in request.cookies:
            resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
        return resp

    try:
        new_data = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON data provided."},
        )

    if new_data is None:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON data provided."},
        )

    ensure_events_file()
    EVENTS_FILE.write_text(json.dumps(new_data, indent=4), encoding="utf-8")
    return JSONResponse(
        content={"status": "success", "message": "Events updated successfully."}
    )


@app.get("/manage")
async def manage_page(request: Request, logout: Optional[str] = Query(default=None)):
    if logout is not None:
        resp = RedirectResponse(url="/", status_code=302)
        resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
        return resp

    logged_in = is_valid_session(request)
    resp = templates.TemplateResponse(
        request,
        "manage.html",
        {"is_logged_in": logged_in, "error": None},
    )
    if not logged_in and SESSION_COOKIE_NAME in request.cookies:
        resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return resp


@app.post("/manage")
async def manage_login(request: Request, password: str = Form(...)):
    if verify_password(password, PASSWORD_HASH):
        token = sign_session({"logged_in": True, "auth_hash": PASSWORD_HASH})
        resp = RedirectResponse(url="/manage", status_code=303)
        resp.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=token,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
            path="/",
        )
        return resp

    return templates.TemplateResponse(
        request,
        "manage.html",
        {"is_logged_in": False, "error": "Incorrect password."},
    )


@app.api_route("/create", methods=["GET", "POST"])
async def create_countdown():
    user_id = generate_unique_id()
    (DATA_DIR / f"{user_id}.json").write_text("[]", encoding="utf-8")
    return JSONResponse(content={"status": "success", "id": user_id})


@app.get("/api/user")
async def get_user_events(id: Optional[str] = Query(default=None)):
    clean_id = sanitize_id(id or "")
    if not clean_id:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "No ID provided."},
        )

    user_file = DATA_DIR / f"{clean_id}.json"
    if not user_file.exists():
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": "User not found."},
        )

    try:
        data = json.loads(user_file.read_text(encoding="utf-8"))
    except Exception:
        data = []
    return JSONResponse(content=data)


@app.post("/api/user")
async def update_user_events(
    request: Request,
    id: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
):
    clean_id = sanitize_id(id or "")
    if not clean_id:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "No ID provided."},
        )

    user_file = DATA_DIR / f"{clean_id}.json"
    if not user_file.exists():
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": "User not found."},
        )

    if action == "set_name":
        body_bytes = await request.body()
        new_name = body_bytes.decode("utf-8", errors="replace").strip()[:100]
        name_file = DATA_DIR / f"{clean_id}_name.txt"
        name_file.write_text(new_name, encoding="utf-8")
        return JSONResponse(content={"status": "success"})

    try:
        new_data = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON data provided."},
        )

    if new_data is None:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid JSON data provided."},
        )

    user_file.write_text(json.dumps(new_data, indent=4), encoding="utf-8")
    return JSONResponse(
        content={"status": "success", "message": "Events updated successfully."}
    )


@app.get("/{user_id}/manage")
@app.get("/{user_id}/manage/")
async def user_manage_page(request: Request, user_id: str):
    if not ID_PATTERN.fullmatch(user_id):
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    clean_id = sanitize_id(user_id)
    page_name = get_page_name(clean_id)
    return templates.TemplateResponse(
        request,
        "user_manage.html",
        {"user_id": clean_id, "page_name": page_name},
    )


@app.get("/{user_id}")
@app.get("/{user_id}/")
async def user_view_page(request: Request, user_id: str):
    if not ID_PATTERN.fullmatch(user_id):
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    clean_id = sanitize_id(user_id)
    page_name = get_page_name(clean_id)
    return templates.TemplateResponse(
        request,
        "user_view.html",
        {"user_id": clean_id, "page_name": page_name},
    )

