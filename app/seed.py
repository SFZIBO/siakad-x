from . import db
from .models import AcademicClass, Course, Lecturer, Student, User


def seed_data():
    if User.query.first():
        return

    users = [
        ("Super Admin", "superadmin@siakad-x.test", "Super Admin"),
        ("Admin Akademik", "admin.akademik@siakad-x.test", "Admin Akademik"),
        ("Dr. Naya Prameswari", "dosen@siakad-x.test", "Dosen"),
        ("Raka Mahendra", "mahasiswa@siakad-x.test", "Mahasiswa"),
        ("Dian Mahendra", "ortu@siakad-x.test", "Orang Tua"),
        ("Keuangan Kampus", "keuangan@siakad-x.test", "Keuangan"),
        ("Pustaka Kampus", "perpus@siakad-x.test", "Perpustakaan"),
    ]
    for name, email, role in users:
        user = User(name=name, email=email, role=role)
        user.set_password("Password123!")
        db.session.add(user)

    db.session.add_all(
        [
            Student(nim="SIA2026001", name="Raka Mahendra", program="Informatika", semester=4, parent_name="Dian Mahendra", ukt_status="Lunas"),
            Student(nim="SIA2026002", name="Laras Sekar", program="Sistem Informasi", semester=2, parent_name="Bayu Sekar", ukt_status="Belum Lunas"),
            Student(nim="SIA2026003", name="Arman Putra", program="Teknik Komputer", semester=6, parent_name="Mira Putra", ukt_status="Cicilan"),
        ]
    )
    db.session.add_all(
        [
            Lecturer(nidn="0426068601", name="Dr. Naya Prameswari", department="Informatika"),
            Lecturer(nidn="0411058202", name="Bima Santoso, M.Kom", department="Sistem Informasi"),
        ]
    )
    db.session.add_all(
        [
            Course(code="IF401", name="Application Security", credits=3, prerequisite="IF301"),
            Course(code="IF301", name="Pemrograman Web", credits=3),
            Course(code="SI220", name="Basis Data Akademik", credits=3),
        ]
    )
    db.session.add_all(
        [
            AcademicClass(name="IF401-A", course_code="IF401", lecturer_name="Dr. Naya Prameswari", schedule="Senin 08:00 Lab Keamanan"),
            AcademicClass(name="SI220-B", course_code="SI220", lecturer_name="Bima Santoso, M.Kom", schedule="Rabu 13:00 Ruang 204"),
        ]
    )
    db.session.commit()
