# Telventory Systems Backend

Backend API untuk **Telventory Systems** yang dibangun menggunakan **FastAPI** dan **Supabase**. Backend ini menyediakan autentikasi, manajemen inventaris aset, dashboard, chatbot AI berbasis RAG, serta pembuatan laporan PDF.

## 🚀 Features

- User Authentication (JWT)
- Role-based Access Control (Superuser, Admin, User)
- Asset Management (CRUD)
- Bulk Import & Restock
- Dashboard Summary
- AI Chatbot (Groq + RAG)
- PDF Report Generation
- Activity Logging

---

## 🛠 Tech Stack

- FastAPI
- Python 3.10+
- Supabase (PostgreSQL + pgvector)
- JWT Authentication
- Groq API
- FastEmbed
- ReportLab

---

## 📂 Project Structure

```text
kptel_backend/
├── app/
│   ├── core/
│   ├── models/
│   ├── routers/
│   ├── services/
│   ├── utils/
│   └── main.py
├── scripts/
├── requirements.txt
└── .env.example
```

---

## ⚙️ Requirements

- Python 3.10+
- Supabase Project
- Groq API Key

---

## 🔧 Installation

Clone repository

```bash
git clone <repository-url>
cd kptel_backend
```

Create virtual environment

```bash
python -m venv venv
```

Activate virtual environment

Windows

```bash
venv\Scripts\activate
```

Linux / macOS

```bash
source venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Copy environment file

```bash
cp .env.example .env
```

Edit `.env` sesuai konfigurasi Supabase dan Groq.

---

## 🗄 Database Initialization

Jalankan migrasi database

```bash
python scripts/init_db.py
```

Generate embedding untuk data lama

```bash
python scripts/backfill_embeddings.py
```

---

## ▶️ Running the Server

```bash
uvicorn app.main:app --reload --port 8787
uvicorn app.main:app --host 0.0.0.0 --reload --port 8787
```

API akan tersedia di

```
http://localhost:8787
```

Swagger Documentation

```
http://localhost:8787/docs
```

---

## 👥 User Roles

| Role | Permission |
|------|------------|
| Superuser | Full Access |
| Admin | Manage Users & Assets |
| User | Read Only |

---

## 📡 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `/api/auth/*` | Authentication |
| `/api/users/*` | User Management |
| `/api/assets/*` | Asset Management |
| `/api/dashboard/*` | Dashboard |
| `/api/tel-ai/*` | AI Chatbot |
| `/api/reports/*` | PDF Reports |

---

## 🤖 Tel AI

Tel AI menggunakan pendekatan **Retrieval-Augmented Generation (RAG)** dengan:

- Groq LLM
- FastEmbed
- pgvector
- Automatic Data Masking

---

## 🔒 Security

- JWT Authentication
- Password Hashing (bcrypt)
- Role-based Authorization
- Sensitive Data Masking

---

## 📄 License

This project is developed for **Telventory Systems**.