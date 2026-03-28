# Matrimony Platform — Backend API

A clean, modular RESTful backend for a matrimony platform built with **Python Tornado** and **SQLite**.

---

## Table of Contents

1. [Tech Stack](#tech-stack)
2. [Project Structure](#project-structure)
3. [Setup & Run](#setup--run)
4. [Running Tests](#running-tests)
5. [API Reference](#api-reference)
6. [Database Schema](#database-schema)
7. [Security Design](#security-design)
8. [Assumptions](#assumptions)

---

## Tech Stack

| Layer     | Choice                                                   |
| --------- | -------------------------------------------------------- |
| Framework | Python Tornado 6.x                                       |
| Database  | SQLite via built-in `sqlite3` (WAL mode)                 |
| Auth      | Stateless Bearer token (64-char hex, 256-bit entropy)    |
| Passwords | PBKDF2-HMAC-SHA256 with 260 000 iterations + random salt |

---

## Project Structure

```
matrimony/
├── app.py                 # Entry point — URL routing, server start
├── requirements.txt
│
├── handlers/
│   ├── base.py            # BaseHandler: CORS, auth helpers, JSON parsing
│   ├── auth.py            # Register / Login / Logout
│   └── profile.py         # Profile CRUD + Search
│
├── models/
│   ├── database.py        # DB init and connection factory
│   ├── user.py            # User CRUD helpers
│   ├── profile.py         # Profile CRUD + search query builder
│   └── token.py           # Token CRUD helpers
│
├── utils/
│   └── helpers.py         # Password hashing, validation, JSON response wrappers
│
└── tests/
    └── test_api.py        # Full integration test suite (pytest + tornado.testing)
```

---

## Setup & Run

### Prerequisites

- Python 3.11 or higher
- pip

### 1 — Clone and install

```bash
git clone https://github.com/manthannaik123/Matrimony_TornadoBE.git
cd matrimony
pip install -r requirements.txt
```

### 2 — Start the server

```bash
python app.py
# Custom port:
python app.py --port=9000
```

Server starts at **`http://localhost:8888`** by default.  
The SQLite file `matrimony.db` is created automatically on first run.

### 3 — Environment variables

| Variable  | Default        | Description                                                   |
| --------- | -------------- | ------------------------------------------------------------- |
| `DB_PATH` | `matrimony.db` | SQLite file path. Set to `:memory:` for ephemeral/test usage. |

---

## Running Tests

```bash
pip install pytest pytest-tornado
python -m pytest tests/ -v
```

The test suite spins up a live Tornado server against an in-memory SQLite DB, covering:

- Registration edge-cases (duplicate email, bad email, short password)
- Login / logout lifecycle
- Profile CRUD (create, read, update, delete)
- Search filters (city, religion, age range, bad range)
- Auth enforcement (401 on every protected endpoint)

---

## API Reference

### Response Envelope

All responses use a consistent JSON envelope:

```jsonc
// Success
{ "success": true,  "data": { ... } }

// Error
{ "success": false, "error": "Human-readable message." }
```

### Authentication Header

Protected endpoints require:

```
Authorization: Bearer <token>
```

---

### Auth Endpoints

#### `POST /api/auth/register`

Create a new user account. Returns the user object and a Bearer token.

**Request body**

```json
{
  "name": "Priya Sharma",
  "email": "priya@example.com",
  "password": "mypassword"
}
```

**Validation rules**

- `name` — required, non-empty string
- `email` — required, valid format
- `password` — required, minimum 8 characters

**Response `201`**

```json
{
  "success": true,
  "data": {
    "user": {
      "id": 1,
      "name": "Priya Sharma",
      "email": "priya@example.com",
      "created_at": "2026-03-23 10:00:00"
    },
    "token": "a3f8c2d1..."
  }
}
```

| Code | Condition                |
| ---- | ------------------------ |
| 201  | Created successfully     |
| 400  | Validation failed        |
| 409  | Email already registered |

---

#### `POST /api/auth/login`

**Request body**

```json
{ "email": "priya@example.com", "password": "mypassword" }
```

**Response `200`**

```json
{
  "success": true,
  "data": {
    "user": { "id": 1, "name": "Priya Sharma", "email": "priya@example.com" },
    "token": "a3f8c2d1..."
  }
}
```

| Code | Condition           |
| ---- | ------------------- |
| 200  | OK                  |
| 400  | Missing fields      |
| 401  | Invalid credentials |

---

#### `POST /api/auth/logout` 🔒

Invalidates the current Bearer token.

**Response `200`**

```json
{ "success": true, "data": { "message": "Logged out successfully." } }
```

---

### Profile Endpoints

All profile endpoints require a valid `Authorization: Bearer <token>` header.

---

#### `POST /api/profiles`

Create a matrimony profile for the current user.

**Request body** (all fields optional)

```json
{
  "age": 28,
  "gender": "Female",
  "religion": "Hindu",
  "city": "Pune",
  "bio": "Software engineer who loves travel.",
  "education": "B.Tech Computer Science",
  "occupation": "Software Engineer"
}
```

**Response `201`**

```json
{
  "success": true,
  "data": {
    "id": 1,
    "user_id": 1,
    "name": "Priya Sharma",
    "email": "priya@example.com",
    "age": 28,
    "gender": "Female",
    "religion": "Hindu",
    "city": "Pune",
    "bio": "Software engineer who loves travel.",
    "education": "B.Tech Computer Science",
    "occupation": "Software Engineer",
    "updated_at": "2026-03-23 10:00:00"
  }
}
```

| Code | Condition              |
| ---- | ---------------------- |
| 201  | Created                |
| 401  | Not authenticated      |
| 409  | Profile already exists |

---

#### `GET /api/profiles/me`

Fetch the authenticated user's own profile.

**Response `200`** — Profile object (same shape as above)

| Code | Condition              |
| ---- | ---------------------- |
| 200  | OK                     |
| 404  | No profile created yet |

---

#### `PUT /api/profiles`

Update the current user's profile. Supports partial updates — only send the fields you want to change.

**Request body** (any subset of profile fields)

```json
{ "city": "Mumbai", "occupation": "Senior Engineer" }
```

**Response `200`** — Updated profile object

---

#### `DELETE /api/profiles`

Delete the current user's profile permanently.

**Response `200`**

```json
{ "success": true, "data": { "message": "Profile deleted successfully." } }
```

---

#### `GET /api/profiles/<id>`

Fetch any user's profile by its numeric profile ID.

**Response `200`** — Profile object

| Code | Condition         |
| ---- | ----------------- |
| 200  | OK                |
| 404  | Profile not found |

---

#### `GET /api/profiles/search`

Search profiles with optional filters and pagination.

**Query parameters**

| Param      | Type    | Description                             |
| ---------- | ------- | --------------------------------------- |
| `min_age`  | integer | Minimum age (inclusive)                 |
| `max_age`  | integer | Maximum age (inclusive)                 |
| `city`     | string  | City name (case-insensitive)            |
| `religion` | string  | Religion (case-insensitive)             |
| `limit`    | integer | Results per page, max 100 (default: 20) |
| `offset`   | integer | Pagination offset (default: 0)          |

**Example request**

```
GET /api/profiles/search?min_age=25&max_age=35&city=pune&religion=hindu&limit=10
```

**Response `200`**

```json
{
  "success": true,
  "data": {
    "results": [
      { "id": 1, "name": "Priya Sharma", "city": "Pune", "religion": "Hindu", "age": 28, ... }
    ],
    "count": 1,
    "offset": 0
  }
}
```

| Code | Condition           |
| ---- | ------------------- |
| 200  | OK                  |
| 400  | `min_age > max_age` |

---

## Database Schema

```sql
-- Users table
CREATE TABLE users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL UNIQUE,
    password   TEXT    NOT NULL,            -- PBKDF2 hash, never plain-text
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Matrimony profiles (one per user, cascade-deleted with user)
CREATE TABLE profiles (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    age        INTEGER,
    gender     TEXT,
    religion   TEXT,
    city       TEXT,
    bio        TEXT,
    education  TEXT,
    occupation TEXT,
    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Auth tokens (invalidated on logout, cascade-deleted with user)
CREATE TABLE tokens (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token      TEXT    NOT NULL UNIQUE,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
```

---

## Security Design

| Concern          | Approach                                                                      |
| ---------------- | ----------------------------------------------------------------------------- |
| Password storage | PBKDF2-HMAC-SHA256, 260 000 iterations, 32-byte random salt per user          |
| Token entropy    | `secrets.token_hex(32)` — 256 bits, cryptographically secure                  |
| Timing attacks   | `hmac.compare_digest` used for password comparison                            |
| SQL injection    | 100% parameterised queries via `sqlite3` placeholder `?`                      |
| Input whitelist  | Profile updates only accept an explicit allowlist of field names              |
| CORS             | Open `*` in development; restrict `Access-Control-Allow-Origin` in production |

---

## Assumptions

1. **One profile per user** — attempting to create a second profile returns `409 Conflict`.
2. **Tokens have no expiry** — they are valid until the user calls `/logout`. Production deployments should add a `expires_at` column and clean up stale tokens.
3. **SQLite is sufficient** for this evaluation. Migrating to PostgreSQL requires changing only `models/database.py`.
4. **No email verification step** — users can log in immediately after registration.
5. **Password policy** — minimum 8 characters. Complexity rules (uppercase, digits, symbols) can be added in `utils/helpers.py` without touching any handler.
6. **Search is case-insensitive** for `city` and `religion` via `LOWER()`.
7. **Passwords are never returned** in any API response.
