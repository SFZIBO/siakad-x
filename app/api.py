from flask import Blueprint, jsonify, request
from jwt import ExpiredSignatureError, InvalidTokenError
from .models import AcademicClass, Course, Material, Student, User
from .security import audit, decode_jwt, issue_jwt, level_config

api = Blueprint("api", __name__)


def bearer_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None, ("Missing Bearer token", 401)
    try:
        payload = decode_jwt(header.removeprefix("Bearer ").strip())
    except ExpiredSignatureError:
        return None, ("Token expired", 401)
    except InvalidTokenError:
        return None, ("Invalid token", 401)
    user = User.query.get(int(payload["sub"]))
    return user, None


@api.route("/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=data.get("email", "").lower()).first()
    if not user or not user.check_password(data.get("password", "")):
        audit("api_login_failed", data.get("email", "unknown"), actor="api")
        return jsonify({"error": "invalid_credentials"}), 401
    audit("api_login_success", user.email, actor="api")
    return jsonify({"token": issue_jwt(user), "token_type": "Bearer", "role": user.role})


@api.route("/students")
def students():
    user, error = bearer_user()
    if error:
        return jsonify({"error": error[0]}), error[1]
    return jsonify(
        {
            "data": [
                {"nim": s.nim, "name": s.name, "program": s.program, "semester": s.semester, "ukt_status": s.ukt_status}
                for s in Student.query.all()
            ],
            "meta": {"requested_by": user.email, "security_level": level_config()["rate_limit"]},
        }
    )


@api.route("/courses")
def courses():
    user, error = bearer_user()
    if error:
        return jsonify({"error": error[0]}), error[1]
    return jsonify({"data": [{"code": c.code, "name": c.name, "credits": c.credits, "prerequisite": c.prerequisite} for c in Course.query.all()]})


@api.route("/classes")
def classes():
    user, error = bearer_user()
    if error:
        return jsonify({"error": error[0]}), error[1]
    return jsonify({"data": [{"name": c.name, "course_code": c.course_code, "lecturer": c.lecturer_name, "schedule": c.schedule} for c in AcademicClass.query.all()]})


@api.route("/mobile/dashboard")
def mobile_dashboard():
    user, error = bearer_user()
    if error:
        return jsonify({"error": error[0]}), error[1]
    return jsonify(
        {
            "profile": {"name": user.name, "role": user.role},
            "notifications": ["Email simulator aktif", "Push notification simulator aktif"],
            "quick_links": ["krs", "khs", "ukt", "lms", "messages"],
        }
    )


@api.route("/materials")
def materials():
    user, error = bearer_user()
    if error:
        return jsonify({"error": error[0]}), error[1]
    return jsonify({"data": [{"title": m.title, "category": m.category, "filename": m.filename, "uploaded_by": m.uploaded_by} for m in Material.query.all()]})


@api.route("/docs")
def api_docs():
    return jsonify(
        {
            "name": "SIAKAD-X REST API",
            "auth": "POST /api/auth/login returns a JWT. Send Authorization: Bearer <token>.",
            "endpoints": ["/api/students", "/api/courses", "/api/classes", "/api/mobile/dashboard", "/api/materials"],
            "api_key_management": "Simulated in Security Configuration for defensive training.",
        }
    )
