# SIAKAD-X

SIAKAD-X adalah **Academic Security Training Lab** untuk pelatihan Application Security dan Bug Bounty secara legal di lingkungan Docker lokal. Aplikasi ini mensimulasikan sistem akademik modern dengan data fiktif, role-based access control, REST API, upload dokumen, audit trail, dan modul pembelajaran secure coding.

Fokus proyek ini adalah defensive security. Tidak ada fitur eksploitasi otomatis dan tidak ada panduan menyerang sistem pihak ketiga.

## Stack

- Backend: Flask
- Database: PostgreSQL
- Frontend: Bootstrap
- Runtime: Docker Compose
- API: REST + JWT

## Menjalankan

```bash
docker compose up --build
```

Buka:

```text
http://localhost:5000
```

## Akun Demo

Semua akun memakai password:

```text
Password123!
```

| Role | Email |
| --- | --- |
| Super Admin | superadmin@siakad-x.test |
| Admin Akademik | admin.akademik@siakad-x.test |
| Dosen | dosen@siakad-x.test |
| Mahasiswa | mahasiswa@siakad-x.test |
| Orang Tua | ortu@siakad-x.test |
| Keuangan | keuangan@siakad-x.test |
| Perpustakaan | perpus@siakad-x.test |

Kode MFA simulator:

```text
123456
```

## Security Level

Ubah `SECURITY_LEVEL` di `docker-compose.yml`:

- `beginner`: baseline, password minimal 6 karakter, upload lebih longgar.
- `intermediate`: account lockout aktif, password lebih kuat, upload lebih ketat.
- `advanced`: password kuat, upload PDF-only, malware scan simulation.

Restart container setelah mengubah level.

## REST API

Ambil token:

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"superadmin@siakad-x.test","password":"Password123!"}'
```

Gunakan token:

```bash
curl http://localhost:5000/api/students \
  -H "Authorization: Bearer <token>"
```

Endpoint tersedia:

- `POST /api/auth/login`
- `GET /api/students`
- `GET /api/courses`
- `GET /api/classes`
- `GET /api/mobile/dashboard`
- `GET /api/materials`
- `GET /api/docs`

## Modul Pelatihan

- Authentication Lab: Password Policy, Session Handling, MFA, Account Lockout.
- Authorization Lab: RBAC, Access Control, Privilege Management.
- Input Validation Lab: Validasi Form, Sanitasi Data, File Validation.
- API Security Lab: JWT, Rate Limiting, API Key Management.
- Upload Security Lab: MIME Validation, File Restriction, Malware Scan Simulation.
- Business Logic Lab: Persetujuan KRS, Prasyarat Mata Kuliah, Pembayaran UKT.
- Logging Lab: Security Event Logging, Audit Trail, Monitoring Dashboard.

## Dokumentasi Internal

Login lalu buka menu **Docs** untuk membaca:

- Arsitektur Sistem
- OWASP Top 10
- Secure Coding Guidelines
- Checklist Pentest Akademik
- Mitigasi Kerentanan
