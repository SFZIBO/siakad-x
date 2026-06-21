from datetime import datetime, timedelta
from pathlib import Path
from flask import Blueprint, current_app, flash, redirect, render_template, request, send_from_directory, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from . import db
from .models import AcademicClass, AuditLog, Course, Lecturer, Material, Message, Student, User
from .security import active_level, audit, level_config, password_policy_errors, require_permission, validate_upload

web = Blueprint("web", __name__)


@web.context_processor
def inject_globals():
    return {"security_level": active_level(), "level_config": level_config()}


@web.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("web.dashboard"))
    return redirect(url_for("web.login"))


@web.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.locked_until and user.locked_until > datetime.utcnow():
            audit("login_blocked", f"locked account {email}", actor=email)
            flash("Akun sedang terkunci oleh simulasi account lockout.", "danger")
            return render_template("login.html")
        if user and user.check_password(password):
            user.failed_logins = 0
            db.session.commit()
            session["pending_mfa_user_id"] = user.id
            session["remember_me"] = bool(request.form.get("remember"))
            audit("login_password_ok", "MFA simulator requested", actor=email)
            return redirect(url_for("web.mfa"))
        if user:
            user.failed_logins += 1
            if level_config()["lockout"] and user.failed_logins >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=10)
            db.session.commit()
        audit("login_failed", f"failed login for {email}", actor=email or "anonymous")
        flash("Email atau password tidak cocok.", "danger")
    return render_template("login.html")


@web.route("/mfa", methods=["GET", "POST"])
def mfa():
    user = db.session.get(User, session.get("pending_mfa_user_id"))
    if not user:
        return redirect(url_for("web.login"))
    if request.method == "POST":
        if request.form.get("code") == "123456":
            login_user(user, remember=session.pop("remember_me", False))
            session.pop("pending_mfa_user_id", None)
            audit("login_success", "MFA simulator passed")
            return redirect(url_for("web.dashboard"))
        audit("mfa_failed", "Invalid simulator code", actor=user.email)
        flash("Kode MFA simulator salah. Gunakan 123456 untuk lab lokal.", "danger")
    return render_template("mfa.html", user=user)


@web.route("/logout")
@login_required
def logout():
    audit("logout", "User ended session")
    logout_user()
    return redirect(url_for("web.login"))


@web.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        audit("password_reset_requested", request.form.get("email", "unknown"))
        flash("Email simulator: tautan reset dicatat di activity log.", "info")
    return render_template("reset_password.html")


@web.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        new_password = request.form.get("new_password", "")
        errors = password_policy_errors(new_password)
        if errors:
            for error in errors:
                flash(error, "danger")
        elif not current_user.check_password(request.form.get("current_password", "")):
            flash("Password lama tidak cocok.", "danger")
        else:
            current_user.set_password(new_password)
            db.session.commit()
            audit("password_changed", "User changed password")
            flash("Password berhasil diperbarui.", "success")
            return redirect(url_for("web.dashboard"))
    return render_template("change_password.html")


@web.route("/sso-simulator")
def sso_simulator():
    flash("Single Sign-On simulator menerima identity provider fiktif KampusID.", "info")
    return redirect(url_for("web.login"))


@web.route("/dashboard")
@login_required
def dashboard():
    cards = {
        "Mahasiswa": ["Biodata", "KRS", "KHS", "Jadwal Kuliah", "Presensi", "Transkrip", "Pembayaran UKT", "Surat Akademik"],
        "Dosen": ["Input Nilai", "Absensi", "Materi Kuliah", "Pengumuman", "Penilaian"],
        "Admin Akademik": ["CRUD Mahasiswa", "CRUD Dosen", "CRUD Mata Kuliah", "CRUD Kelas", "Manajemen Semester", "Manajemen Role"],
        "Super Admin": ["Manajemen Role", "Security Configuration", "Audit Trail", "API Documentation"],
        "Orang Tua": ["Tagihan UKT", "KHS Anak", "Pesan Akademik"],
        "Keuangan": ["Pembayaran UKT", "Rekonsiliasi", "Audit Keuangan"],
        "Perpustakaan": ["Peminjaman", "Denda", "Dokumen Digital"],
    }
    return render_template(
        "dashboard.html",
        widgets=cards.get(current_user.role, []),
        students=Student.query.limit(5).all(),
        classes=AcademicClass.query.all(),
        logs=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(6).all(),
    )


@web.route("/admin", methods=["GET", "POST"])
@login_required
@require_permission("admin")
def admin():
    model = request.args.get("model", "students")
    if request.method == "POST":
        if model == "students":
            db.session.add(Student(nim=request.form["nim"], name=request.form["name"], program=request.form["program"], semester=int(request.form["semester"]), parent_name=request.form.get("parent_name"), ukt_status=request.form.get("ukt_status", "Belum Lunas")))
        elif model == "lecturers":
            db.session.add(Lecturer(nidn=request.form["nidn"], name=request.form["name"], department=request.form["department"]))
        elif model == "courses":
            db.session.add(Course(code=request.form["code"], name=request.form["name"], credits=int(request.form["credits"]), prerequisite=request.form.get("prerequisite")))
        elif model == "classes":
            db.session.add(AcademicClass(name=request.form["name"], course_code=request.form["course_code"], lecturer_name=request.form["lecturer_name"], schedule=request.form["schedule"]))
        db.session.commit()
        audit("admin_crud_create", f"created {model}")
        flash("Data fiktif berhasil ditambahkan.", "success")
        return redirect(url_for("web.admin", model=model))
    datasets = {
        "students": Student.query.all(),
        "lecturers": Lecturer.query.all(),
        "courses": Course.query.all(),
        "classes": AcademicClass.query.all(),
    }
    return render_template("admin.html", model=model, rows=datasets.get(model, []))


@web.route("/lms", methods=["GET", "POST"])
@login_required
@require_permission("lms")
def lms():
    if request.method == "POST":
        filename, error = validate_upload(request.files.get("file"))
        if error:
            flash(error, "danger")
        else:
            saved_as = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{filename}"
            request.files["file"].save(Path(current_app.config["UPLOAD_FOLDER"]) / saved_as)
            db.session.add(Material(title=request.form["title"], filename=saved_as, category=request.form.get("category", "Materi"), uploaded_by=current_user.email))
            db.session.commit()
            audit("file_uploaded", saved_as)
            flash("Dokumen berhasil diunggah ke file system lab.", "success")
    return render_template("lms.html", materials=Material.query.order_by(Material.created_at.desc()).all())


@web.route("/download/<path:filename>")
@login_required
def download(filename):
    audit("file_downloaded", filename)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename, as_attachment=True)


@web.route("/messaging", methods=["GET", "POST"])
@login_required
def messaging():
    if request.method == "POST":
        db.session.add(Message(sender=current_user.email, recipient_role=request.form["recipient_role"], subject=request.form["subject"], body=request.form["body"]))
        db.session.commit()
        audit("message_sent", request.form["subject"])
        flash("Email, push notification, dan internal message simulator telah dicatat.", "success")
    messages = Message.query.order_by(Message.created_at.desc()).limit(20).all()
    return render_template("messaging.html", messages=messages)


@web.route("/labs")
@login_required
def labs():
    return render_template("labs.html")


@web.route("/audit")
@login_required
@require_permission("audit")
def audit_page():
    return render_template("audit.html", logs=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(100).all())


@web.route("/docs")
@login_required
def docs():
    return render_template("docs.html")


@web.route("/security-config", methods=["GET", "POST"])
@login_required
@require_permission("audit")
def security_config():
    if request.method == "POST":
        flash("Untuk Docker lokal, ubah SECURITY_LEVEL di docker-compose.yml lalu restart container.", "info")
        audit("security_config_viewed", request.form.get("level", active_level()))
    return render_template("security_config.html")
