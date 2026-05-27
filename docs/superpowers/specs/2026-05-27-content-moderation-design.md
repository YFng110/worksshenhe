# Content Moderation System Design

## Overview

An AI content compliance checking platform. Users upload AI-generated text and image files. The system auto-moderates via a configurable rule engine, flags suspicious content for manual review, and provides a review dashboard. Designed for ~3,000 files/day, built with FastAPI + Celery + Vue 3.

## Architecture

```
Vue 3 Frontend (Element Plus)
       │ HTTP + WebSocket
       ▼
FastAPI (API Layer)
       │
       ├──► Redis (Celery Broker)
       │        │
       │        ▼
       │    Celery Workers
       │    ├ Text moderation
       │    └ Image moderation
       │
       └──► PostgreSQL
```

### Core Flow

1. User uploads file → API stores file → dispatches Celery task → returns "pending"
2. Celery Worker runs rule engine → produces result (passed/flagged/rejected) → writes to DB
3. Frontend polls or receives WebSocket push → flagged items appear in review queue
4. Reviewer makes final verdict on flagged items

## Tech Stack

| Layer | Choice |
|-------|--------|
| Backend | Python 3.12+, FastAPI |
| Async Tasks | Celery + Redis (broker) |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| Frontend | Vue 3, TypeScript, Element Plus |
| State | Pinia |
| Build | Vite |
| Auth | JWT (python-jose + bcrypt) |

## Rule Engine

Three layers, each independently configurable:

### Layer 1: Text Rules

| Rule Type | Implementation | Notes |
|-----------|---------------|-------|
| Keyword Blacklist | Aho-Corasick automaton (pyahocorasick) | O(n) scan; supports exact + regex |
| Keyword Whitelist | Same as blacklist, inverted | Overrides blacklist matches |
| NLP Semantic | HuggingFace / local model | Detect discrimination, abuse, grooming; optional module |

### Layer 2: Image Rules

| Rule Type | Implementation | Notes |
|-----------|---------------|-------|
| NSFW Detection | Local lightweight model (nudenet / opennsfw2) | Nudity/explicit判定 |
| OCR + Text Check | PaddleOCR / EasyOCR → text pipeline | Extracts text from images, feeds to text rules |
| Image Classification | Pluggable classifier | Violence, weapons; future expansion |

### Layer 3: Composite Rules (Rule Groups)

Admins compose atomic rules with AND/OR logic:

```
Group "Suspicious Ad":
  OCR contains phone_number AND NSFW score > 0.7
  → Action: reject

Group "Borderline Text":
  keyword hits >= 3 OR NLP negative probability > 0.8
  → Action: flag
```

### Verdict Levels

- **Passed** — no rules triggered
- **Flagged** — rules triggered but below rejection threshold → manual review
- **Rejected** — high-confidence rule triggered → auto-reject

## Data Model

### users

| Column | Type | Notes |
|--------|------|-------|
| id | UUID, PK | |
| username | varchar(64) | unique |
| password_hash | varchar(256) | bcrypt |
| role | enum('admin','reviewer') | admin manages rules; reviewer only reviews |
| created_at | timestamp | |

### files

| Column | Type | Notes |
|--------|------|-------|
| id | UUID, PK | |
| filename | varchar(512) | original filename |
| storage_path | varchar(1024) | local/object storage path |
| file_type | enum('text','image') | |
| file_size | bigint | bytes |
| content_text | text | extracted text (for text files, stored inline; for images, OCR result) |
| uploader_id | FK→users | |
| status | enum('pending','processing','passed','flagged','rejected') | |
| created_at | timestamp | |

### rules

| Column | Type | Notes |
|--------|------|-------|
| id | UUID, PK | |
| name | varchar(128) | |
| rule_type | enum('keyword_black','keyword_white','nsfw','ocr','nlp_semantic') | |
| config | jsonb | type-specific config (keywords list, thresholds, model name) |
| enabled | boolean | toggle on/off live |
| created_at | timestamp | |

### rule_groups

| Column | Type | Notes |
|--------|------|-------|
| id | UUID, PK | |
| name | varchar(128) | |
| logic_expr | varchar(1024) | e.g. "r1 AND (r2 OR r3)" |
| action | enum('flag','reject') | |
| priority | int | lower = earlier execution |
| enabled | boolean | |
| created_at | timestamp | |

### reviews

| Column | Type | Notes |
|--------|------|-------|
| id | UUID, PK | |
| file_id | FK→files | |
| reviewer_id | FK→users | |
| verdict | enum('passed','rejected') | final human decision |
| comment | text | review notes |
| reviewed_at | timestamp | |

## API Design

All RESTful. Auth: JWT Bearer Token. Real-time: WebSocket.

### Auth

```
POST /api/auth/login       # → { access_token }
POST /api/auth/register    # admin invite only
```

### Files

```
POST   /api/files/upload    # multipart upload → { file_id, status: "pending" }
GET    /api/files           # paginated list, filter by status, uploader, date
GET    /api/files/{id}      # detail + moderation results
DELETE /api/files/{id}
```

### Reviews

```
GET    /api/reviews              # flagged queue (paginated)
POST   /api/reviews/{file_id}    # submit verdict { verdict, comment }
GET    /api/reviews/history      # review history
```

### Rules (admin only)

```
GET    /api/rules
POST   /api/rules
PUT    /api/rules/{id}
DELETE /api/rules/{id}
PATCH  /api/rules/{id}/toggle    # quick enable/disable

GET    /api/rule-groups
POST   /api/rule-groups
PUT    /api/rule-groups/{id}
DELETE /api/rule-groups/{id}
```

### Stats

```
GET /api/stats/overview   # today's passed/flagged/rejected, throughput
GET /api/stats/trends     # last 7/30 days daily breakdown
```

### WebSocket

```
WS /ws/{user_id}   # pushes status changes: { file_id, status }
```

## Frontend Pages

Vue 3 + Element Plus + Pinia. Six pages:

### 1. Login `/login`
Username + password form. Redirects to dashboard on success.

### 2. Dashboard `/dashboard`
- Today's throughput, passed/flagged/rejected ratio (pie chart)
- Last 7-day trend (line chart)

### 3. Upload `/upload`
- Drag-and-drop / click upload area, supports batch
- Real-time per-item status display (pending → processing → passed/flagged/rejected)

### 4. File List `/files`
- Table: filename, type, size, upload time, status, rules hit
- Filters: status, date range, keyword search
- Expand row for detail + content preview + hit rules breakdown

### 5. Review Desk `/review`
- Left: flagged file queue
- Right: selected file content + AI reasoning (which rules hit)
- Bottom: Pass / Reject buttons + comment input
- Auto-advance to next after verdict

### 6. Rule Management `/rules` (admin)
- Rule list: name, type, enabled toggle, edit/delete
- Rule group list: name, logic expression, action, priority, drag-to-reorder
- Create/Edit via Drawer with type-specific config form

### Navigation

```
Sidebar:
  ├ Dashboard
  ├ Upload
  ├ Files       (badge: flagged count)
  ├ Review      (badge: flagged count)
  └ Rules       (admin only)
```

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app, startup/shutdown
│   ├── config.py            # settings from env
│   ├── database.py           # SQLAlchemy async engine + session
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic request/response schemas
│   ├── api/                  # route handlers
│   │   ├── auth.py
│   │   ├── files.py
│   │   ├── reviews.py
│   │   ├── rules.py
│   │   └── stats.py
│   ├── services/             # business logic
│   │   ├── rule_engine/
│   │   │   ├── __init__.py
│   │   │   ├── base.py       # abstract rule interface
│   │   │   ├── keyword.py    # AC automaton keyword matching
│   │   │   ├── nsfw.py       # NSFW image detection
│   │   │   ├── ocr.py        # OCR extraction
│   │   │   ├── nlp.py        # NLP semantic analysis
│   │   │   └── group.py      # composite rule evaluation
│   │   ├── moderation.py     # orchestration: run all rules, produce verdict
│   │   └── storage.py        # file storage abstraction
│   ├── ws.py                 # WebSocket manager
│   └── auth.py               # JWT helpers + dependencies
├── worker/
│   └── celery_app.py         # Celery app + task definitions
├── alembic/                   # DB migrations
├── requirements.txt
└── Dockerfile

frontend/
├── src/
│   ├── views/
│   │   ├── LoginView.vue
│   │   ├── DashboardView.vue
│   │   ├── UploadView.vue
│   │   ├── FileListView.vue
│   │   ├── ReviewDeskView.vue
│   │   └── RulesView.vue
│   ├── components/
│   ├── stores/               # Pinia stores
│   ├── api/                  # axios client + API functions
│   ├── router/
│   └── App.vue
├── package.json
└── vite.config.ts
```

## Non-Functional Notes

- **File storage**: Local filesystem for development (organized by date), swappable to S3/MinIO via storage abstraction
- **Keywords loaded at startup and hot-reloaded** when rules change (Redis pub/sub signal to workers)
- **Image models lazy-loaded** on first use, kept in memory per worker
- **No external API calls by default** — all models run locally. External APIs (e.g., Alibaba Cloud content moderation) are optional plugins
