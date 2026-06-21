from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
import jwt
from flask import abort, current_app, flash, redirect, request, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename
from . import db
from .models import AuditLog

ROLE_PERMISSIONS = {
    "Super Admin": {"admin", "academic", "finance", "library", "lms", "api", "audit"},
    "Admin Akademik": {"admin", "academic", "lms", "audit"},
    "Dosen": {"lecturer", "lms", "academic"},
    "Mahasiswa": {"student", "lms"},
    "Orang Tua": {"parent", "finance"},
    "Keuangan": {"finance", "audit"},
    "Perpustakaan": {"library", "audit"},
}

LEVELS = {
    "beginner": {
        "password_min": 6,
        "lockout": False,
        "allowed_uploads": {"pdf", "png", "jpg", "jpeg", "txt"},
        "rate_limit": "informational",
    },
    "intermediate": {
        "password_min": 10,
        "lockout": True,
        "allowed_uploads": {"pdf", "png", "jpg", "jpeg"},
        "rate_limit": "simulated",
    },
    "advanced": {
        "password_min": 14,
        "lockout": True,
        "allowed_uploads": {"pdf"},
        "rate_limit": "strict simulation",
    },
}


def active_level():
    return current_app.config.get("SECURITY_LEVEL", "beginner")


def level_config():
    return LEVELS.get(active_level(), LEVELS["beginner"])


def audit(event, detail="", actor=None):
    db.session.add(
        AuditLog(
            actor=actor or (current_user.email if current_user.is_authenticated else "anonymous"),
            event=event,
            detail=detail,
            ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
        )
    )
    db.session.commit()


def password_policy_errors(password):
    cfg = level_config()
    errors = []
    if len(password) < cfg["password_min"]:
        errors.append(f"Minimal {cfg['password_min']} karakter.")
    if active_level() in {"intermediate", "advanced"}:
        checks = [
            any(c.islower() for c in password),
            any(c.isupper() for c in password),
            any(c.isdigit() for c in password),
        ]
        if not all(checks):
            errors.append("Gunakan huruf besar, huruf kecil, dan angka.")
    if active_level() == "advanced" and not any(not c.isalnum() for c in password):
        errors.append("Tambahkan minimal satu simbol.")
    return errors


def require_permission(permission):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("web.login"))
            allowed = ROLE_PERMISSIONS.get(current_user.role, set())
            if permission not in allowed:
                audit("authorization_denied", f"{permission} blocked")
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def validate_upload(file_storage):
    if not file_storage or not file_storage.filename:
        return None, "Pilih file terlebih dahulu."
    filename = secure_filename(file_storage.filename)
    ext = Path(filename).suffix.lower().lstrip(".")
    allowed = level_config()["allowed_uploads"]
    if ext not in allowed:
        return None, f"Level {active_level()} hanya mengizinkan: {', '.join(sorted(allowed))}."
    if active_level() == "advanced" and "sample-malware" in filename.lower():
        return None, "Malware scan simulation menolak nama file berisiko."
    return filename, None


def issue_jwt(user):
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "exp": datetime.utcnow() + timedelta(hours=2),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def decode_jwt(token):
    return jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
