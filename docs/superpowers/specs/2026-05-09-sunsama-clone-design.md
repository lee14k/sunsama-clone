# Sunsama Clone — Design

**Date:** 2026-05-09
**Status:** Approved for planning
**Owner:** kailee

## Goal

Build a personal-use clone of [Sunsama](https://www.sunsama.com) — a daily planning app — minus its calendar/integration features. The user will use this daily on desktop (Chromium-based) and on iPhone (Safari + a Scriptable widget showing today's task list).

## In scope

The full Sunsama feature set except external calendar sync and external integrations:

- **Daily planning ritual** — review yesterday, pull from backlog, estimate, time-block, confirm.
- **Today view** — list of today's tasks (drag to reorder), local time-blocking timeline.
- **Daily shutdown ritual** — reflect, roll over incomplete tasks, confirm.
- **Focus mode** — per-task timer with optional Pomodoro target; only one active session at a time.
- **Tasks** — title, markdown notes, time estimate, channel, subtasks, recurrence link.
- **Channels** — color-coded project/area buckets.
- **Backlog** — unscheduled tasks, optionally per-channel filter.
- **Recurring tasks** — RFC 5545 RRULE templates that generate concrete task instances.
- **Move between days, backlog, archive.**
- **Snooze / reschedule** via task move.
- **Archive + search.**
- **Weekly objectives.**
- **Weekly review ritual.**
- **Week view** — Mon–Sun grid, drag tasks across days.
- **Keyboard shortcuts** — at minimum: `n` for new task on the focused list, `j`/`k` to move selection, `enter` to open task detail, `x` to toggle complete, `f` to start focus, `cmd+k` for quick add, `?` for shortcut help.
- **Quick add** — a `cmd+k` palette opens an input from any page. Submit creates a task with `planned_date = today`, `channel_id = null`. Available on mobile as the `+` bottom-tab button.
- **iPhone Scriptable widget** showing today's tasks (read-only; tap opens app).

## Out of scope

Explicit non-goals to prevent creep:

- External calendar sync (Google/Apple/Outlook) — `time_blocks` are local-only.
- Integrations (GitHub/Linear/Slack/Asana/Notion).
- Multi-user / sharing — schema supports it (`user_id` on every row) but no UI.
- Native iOS/Android apps — mobile is Safari + the Scriptable widget.
- Offline mode — online-required; server is source of truth.
- Notifications/reminders (push, email, SMS). Tab title shows active focus session as the only ambient signal.
- Tags / labels — channels are the only categorization.
- Custom themes — one light + one dark.
- Time-tracking analytics / exports.
- Hard delete UI — archive only.
- Bulk import.

Hooks left in for future work without rewrites:
- A future calendar sync layer can populate `time_blocks` with an `external_id` column.
- Multi-user becomes a UI/auth change; schema is ready.
- Future widget-write (check off from widget) is one new endpoint; data model unchanged.

## Architecture

A single Railway service with one Docker image. A FastAPI backend serves a JSON API at `/api/v1/*` and OAuth at `/auth/*`, and serves the Vite-built React SPA for everything else (with a fallback to `index.html` so the SPA router handles unknown paths).

```
┌────────────────────────────────────────────────────────────────┐
│  Railway service: sunsama-clone                                │
│                                                                │
│   ┌──────────────────┐          ┌──────────────────┐           │
│   │  FastAPI         │          │  React + Vite    │           │
│   │  /api/v1/*       │  ◄────── │  SPA (built)     │           │
│   │  /auth/*         │          │  served at /     │           │
│   │                  │          │                  │           │
│   │  - Google OAuth  │          │  - TanStack      │           │
│   │  - Sessions      │          │    Query         │           │
│   │  - REST handlers │          │  - TanStack      │           │
│   │  - APScheduler   │          │    Router        │           │
│   └────────┬─────────┘          │  - @dnd-kit      │           │
│            │                    └──────────────────┘           │
│            ▼                                                   │
│   ┌──────────────────┐                                         │
│   │  Postgres        │ ◄───── Railway managed                  │
│   │  (SQLAlchemy)    │                                         │
│   └──────────────────┘                                         │
└────────────────────────────────────────────────────────────────┘
                           ▲
                           │ HTTPS, Bearer token
                           │
                ┌──────────┴──────────┐
                │  Scriptable widget  │
                │  on iPhone          │
                └─────────────────────┘
```

**Why a single service.** Same-origin cookies for browser auth, zero CORS overhead, one Railway deploy, one URL. The SPA + JSON API split is the right shape for the heavy interactive UI (drag-drop, timelines, focus timer); SSR offers little for a single-user authenticated app.

## Repo layout

```
sunsama-clone/
├── client/                    # React + Vite SPA
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── server/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py
│   │   ├── auth.py
│   │   ├── db.py
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic models
│   │   ├── recurring.py       # RRULE expansion
│   │   ├── scheduler.py       # APScheduler nightly job
│   │   └── routers/
│   ├── alembic/
│   ├── pyproject.toml
│   └── alembic.ini
├── scriptable/
│   └── widget.js              # iOS Scriptable widget
├── docs/superpowers/specs/    # this doc
├── Dockerfile                 # multi-stage build
└── railway.json
```

Dev workflow: `vite` (client) and `uvicorn --reload` (server) run separately; Vite proxies `/api` and `/auth` to uvicorn. Prod: a single container with the built `client/dist` copied into the FastAPI image.

## Data model

Twelve tables. Single user in practice, but every owned row carries `user_id` for FK consistency and easy multi-user later.

```
users
  id (uuid pk)
  email (text unique), name, picture_url, allowed (bool)
  created_at, last_login_at

sessions                              -- browser cookie sessions
  id (uuid pk)                        -- the cookie value
  user_id (fk users)
  expires_at, created_at

api_tokens                            -- long-lived bearer tokens (widget)
  id (uuid pk)
  user_id (fk users)
  name (text)                         -- "iPhone widget"
  token_hash (text)                   -- argon2 hash of bearer
  last_used_at, created_at, revoked_at

channels
  id (uuid pk)
  user_id (fk users)
  name (text), color (text), position (numeric)
  archived_at, created_at

tasks
  id (uuid pk)
  user_id (fk users)
  channel_id (fk channels, nullable)
  recurring_template_id (fk recurring_task_templates, nullable)
  title (text), notes (text)          -- notes is markdown
  estimated_minutes (int, nullable)
  planned_date (date, nullable)       -- null = backlog
  position (numeric)                  -- ordering within (planned_date) bucket
  completed_at, archived_at, created_at, updated_at

subtasks
  id (uuid pk)
  task_id (fk tasks, on delete cascade)
  title (text), completed (bool), position (numeric)
  created_at

time_blocks                           -- local time-blocking
  id (uuid pk)
  user_id (fk users)
  task_id (fk tasks, nullable)        -- null = ad-hoc block
  title (text, nullable)              -- override or for ad-hoc blocks
  start_at, end_at (timestamptz)
  created_at

focus_sessions
  id (uuid pk)
  user_id (fk users)
  task_id (fk tasks)
  started_at (timestamptz), ended_at (timestamptz, nullable)
  duration_seconds (int, nullable)    -- populated on stop
  target_minutes (int, nullable)      -- pomodoro target if set
  reason (text, nullable)             -- "stop", "pause", "auto_stopped"
  created_at

recurring_task_templates
  id (uuid pk)
  user_id (fk users)
  channel_id (fk channels, nullable)
  title, notes, estimated_minutes
  rrule (text)                        -- RFC 5545
  last_generated_date (date, nullable)
  created_at, paused_at

weekly_objectives
  id (uuid pk)
  user_id (fk users)
  week_start_date (date)              -- Monday
  title, description, position
  completed_at, created_at

daily_logs                            -- planner / shutdown ritual state
  id (uuid pk)
  user_id (fk users)
  date (date)                         -- (user_id, date) unique
  planner_completed_at, shutdown_completed_at
  reflection (text)                   -- shutdown reflection

weekly_reviews
  id (uuid pk)
  user_id (fk users)
  week_start_date (date)              -- (user_id, week_start_date) unique
  completed_at, reflection (text)
```

### Design decisions

- **`planned_date IS NULL` = backlog.** No separate "in_backlog" status. "Today" is a query (`planned_date = CURRENT_DATE`), not a column.
- **Today is the default.** Quick-add creates with `planned_date = today`. The app lands on `/today`.
- **`time_blocks` separate from `tasks`.** Lets one task split across multiple sessions (e.g., morning + afternoon block of "draft Q3 plan"), and supports non-task blocks (lunch, meetings) without a polymorphic mess.
- **`focus_sessions` is the source of truth for actual time spent.** No `actual_minutes` column on `tasks`; aggregate at read time. Always correct, no sync risk.
- **Recurring tasks generate concrete `tasks` rows.** Editing one instance never touches siblings. The template's `last_generated_date` advances forward; expansion is idempotent.
- **`position` is `numeric`** (not int) to allow fractional inserts during drag-drop without renumbering. Periodic compaction job possible if/when needed.
- **No hard delete.** `archived_at` removes from views; rows persist forever. Future export/cleanup is a small additive feature.

## Pages and routing

TanStack Router, typed routes, search-param state. All routes auth-gated except login and OAuth callback.

```
/                          → redirects to /today
/today                     → today view (three-pane desktop, list/timeline tabs mobile)
/day/:date                 → past/future day view (same shell as /today)
/week                      → week view (Mon–Sun grid, drag across days)
/week/:weekStart           → specific week
/backlog                   → full backlog with channel filter
/channels                  → channel manager (rename, recolor, reorder, archive)
/archive                   → completed + archived (search + filter)
/objectives                → weekly objectives (current + history)
/recurring                 → recurring task templates (CRUD)
/settings                  → API tokens, working hours, theme, ritual auto-open prefs
/login                     → Google sign-in
/auth/callback             → OAuth callback
```

**Search params as state:**

- `/today?focus=<task_id>` — focus mode pinned to a task
- `/today?ritual=plan` or `?ritual=shutdown` — opens the ritual modal
- `/today?task=<id>` — opens task detail panel
- `/backlog?channel=<id>` — channel filter
- `/archive?q=<search>` — search query

Encoding ritual state in the URL means refresh during a planner ritual keeps you in it.

### Layout components

| Component | Purpose |
|-----------|---------|
| `<AppShell>` | Wraps auth'd routes; three-pane on desktop, bottom-tabs on mobile |
| `<DayView>` | Used by `/today` and `/day/:date`; same component, different params |
| `<WeekView>` | Mon–Sun grid; drag tasks across day columns |
| `<TaskRow>` | One task in any list (drag handle, checkbox, title, estimate, channel-color dot, focus button) |
| `<TaskDetail>` | Slide-over panel via `?task=<id>`; full editor |
| `<Timeline>` | Vertical time grid; renders `time_blocks`; drop targets at 15-min slots |
| `<Sidebar>` | Channels + backlog teaser + nav links (desktop); drawer on mobile |
| `<FocusBar>` | Fixed bottom strip with active focus session |
| `<RitualModal>` | Multi-step wizard for planner / shutdown / weekly review |

### Mobile differences

- `<AppShell>` collapses to single-pane + bottom tabs (Today / Week / Backlog / +).
- `<TaskDetail>` becomes a full-screen sheet.
- Today screen has a List ↔ Timeline toggle.
- Sidebar opens as a left drawer.
- Time-blocking uses tap-to-place: tap a task → tap a time slot.

## Key flows

### Daily planner ritual

**Trigger:** opening `/today` for the first time on a day where `daily_logs.planner_completed_at IS NULL`. A button surfaces it later or for past days.

Steps (each a panel of one modal, with Next/Back):

1. **Review yesterday.** List of yesterday's incomplete tasks. Per task: `Move to today` (default) · `Move to backlog` · `Mark done` · `Drop` (archive).
2. **Pull from backlog.** Today's list so far + the backlog grouped by channel. Drag from backlog to today, or click `+`.
3. **Estimate.** Today's tasks with inline estimate input. Total estimated vs working-hours capacity shown; soft warning if over.
4. **Time-block (optional).** Drag tasks onto a vertical timeline. Skippable.
5. **Confirm.** Sets `daily_logs.planner_completed_at = now()`.

Each step writes immediately. The ritual is a guided wrapper around normal mutations.

### Time-blocking

The timeline pane renders `time_blocks` as positioned cards (Y from `start_at`, height from duration). Hourly grid spans `working_hours_start` to `working_hours_end + 2h`.

- **Drag a task from list onto timeline** → creates a `time_block` with `task_id`, `start_at` snapped to a 15-min grid, `end_at = start_at + estimated_minutes` (or 30 default).
- **Resize** updates `end_at`; **drag** updates both.
- **Click an empty slot** creates an ad-hoc block (title-only, no `task_id`).
- **Splitting** = drag the same task onto the timeline twice; two `time_blocks` reference the same `task_id`.
- **Mobile:** tap-to-place is the primary interaction. Drag works on touch but is clunky on a phone.

### Focus mode

**Trigger:** focus icon on a task → URL gets `?focus=<task_id>` → `<FocusBar>` shows + a `focus_sessions` row created (`started_at = now()`, `ended_at = null`).

While focused:
- Timer counts up (or down if a target is set; default 25min Pomodoro available).
- Bar shows: task title, channel dot, elapsed, pause, stop, "Open task."
- **Only one active session.** Starting a new focus auto-stops the previous (`reason = "auto_stopped"`).
- Tab title becomes `25:00 · Draft Q3 plan` so it's visible across tabs.

**Stop / browser close:** `ended_at = now()`, `duration_seconds` computed and stored. If the browser closes without stop, the session stays open. On next page load the backend detects sessions started in the last 24h with `ended_at IS NULL` and the UI prompts: "You had a focus session running. Save it? Discard?"

**Pause:** stops the current session with `reason = "pause"`. Resume = a new session.

### Daily shutdown ritual

**Trigger:** a button on `/today` always available. Optional reminder at end of working hours.

Steps:
1. **Reflect.** Show today's completed vs. uncompleted tasks. Free-text saved to `daily_logs.reflection`.
2. **Roll over.** For each incomplete: `Move to tomorrow` · `Move to backlog` · `Drop`.
3. **Confirm.** Sets `daily_logs.shutdown_completed_at = now()`.

### Weekly review

**Trigger:** a button on `/week`, encouraged on Sunday/Monday.

Steps:
1. **Review last week's objectives.** Mark complete or carry over.
2. **Set this week's objectives.** 3–5 short titles + optional descriptions.
3. **Reflect.** Free-text saved to `weekly_reviews.reflection`.

### Recurring task generation

Lazy-on-load + nightly safety net.

- **Lazy:** when `/today` loads, the backend checks templates with `last_generated_date < today` and `paused_at IS NULL`. For each, advance the RRULE from `last_generated_date`; for any occurrence on or before today, create a `tasks` row and update `last_generated_date`.
- **Nightly:** APScheduler runs the same logic at 4am local for all active templates.

`python-dateutil`'s `rrule` parser handles RFC 5545. Editing a template only affects future generations; existing instances are unchanged.

## API surface

REST under `/api/v1`, JSON in/out, Pydantic models on both sides. Cookie auth for browser, `Authorization: Bearer <token>` for the widget. Same handlers; auth middleware accepts both.

### Conventions

- IDs are UUIDs.
- Timestamps ISO 8601 UTC; dates `YYYY-MM-DD`.
- Mutations return the full updated resource (so TanStack Query patches its cache).
- List endpoints accept `?since=<iso>` for cheap polling.
- Errors: `{"error": "code", "message": "..."}` with 4xx/5xx.

### Auth

```
GET    /auth/google/login         → 302 to Google
GET    /auth/google/callback      → sets session cookie, redirects to /
POST   /auth/logout               → clears session
GET    /api/v1/me                 → current user
GET    /api/v1/tokens             → list api_tokens (metadata only)
POST   /api/v1/tokens             → { name } → returns { token } ONCE
DELETE /api/v1/tokens/:id         → revoke
```

### Tasks

```
GET    /api/v1/tasks?date=YYYY-MM-DD                 → tasks for a day
GET    /api/v1/tasks?backlog=1&channel_id=…          → backlog (optionally per channel)
GET    /api/v1/tasks/:id                             → with subtasks, time_blocks, focus stats
POST   /api/v1/tasks                                 → create (defaults planned_date=today)
PATCH  /api/v1/tasks/:id                             → partial update
POST   /api/v1/tasks/:id/complete                    → toggle completed_at
POST   /api/v1/tasks/:id/archive                     → set archived_at
POST   /api/v1/tasks/:id/move                        → { planned_date | "backlog", position }
POST   /api/v1/tasks/reorder                         → { ids: [...], context: { date | "backlog" } }
```

`reorder` is a single bulk endpoint: drag-drop produces a known full ordering, so sending it whole atomically avoids partial-failure races.

### Subtasks

```
POST   /api/v1/tasks/:id/subtasks                    → create
PATCH  /api/v1/subtasks/:id                          → update title / completed
POST   /api/v1/tasks/:id/subtasks/reorder            → bulk reorder
DELETE /api/v1/subtasks/:id
```

### Time blocks

```
GET    /api/v1/time-blocks?date=YYYY-MM-DD
POST   /api/v1/time-blocks                           → { task_id?, title?, start_at, end_at }
PATCH  /api/v1/time-blocks/:id                       → reschedule / resize
DELETE /api/v1/time-blocks/:id
```

### Focus sessions

```
GET    /api/v1/focus/active                          → current open session (or null)
POST   /api/v1/focus/start                           → { task_id, target_minutes? }; auto-stops previous
POST   /api/v1/focus/stop                            → closes active session
POST   /api/v1/focus/pause                           → same as stop, reason="pause"
GET    /api/v1/focus/sessions?task_id=…              → history per task
```

### Channels, recurring, objectives, daily-logs, weekly-reviews

Standard REST: `GET`, `POST`, `PATCH`, `DELETE` per resource. No surprises.

### Widget endpoint

Optimized for Scriptable: small, denormalized, no joins to follow.

```
GET /api/v1/widget/today
```

```json
{
  "date": "2026-05-09",
  "now": "2026-05-09T15:42:00Z",
  "stats": { "completed": 3, "total": 7, "estimated_minutes": 245, "actual_minutes": 132 },
  "active_focus": {
    "task_id": "…",
    "task_title": "Draft Q3 plan",
    "started_at": "2026-05-09T15:30:00Z",
    "target_minutes": 25
  },
  "tasks": [
    {
      "id": "…",
      "title": "Reply to design feedback",
      "channel_color": "#d8c8a8",
      "estimated_minutes": 30,
      "completed": false,
      "scheduled_at": "2026-05-09T16:00:00Z"
    }
  ]
}
```

The widget API gets its own purpose-shaped endpoint rather than a generic `?include=` parameter — Scriptable scripts are easier to reason about when the JSON is exactly what they need, and the contract is narrow enough to rev independently.

### Versioning

`/api/v1` so `/api/v2` can land without breaking the widget. The widget pins to `v1`.

## Auth model

- **Browser:** Google OAuth via Authlib → on success, server creates a `sessions` row and sets a signed httpOnly secure cookie. Cookie value = session id; session lookup on every request via FastAPI dependency.
- **Widget:** user generates a long-lived token in `/settings`. Server stores `argon2(token)` in `api_tokens.token_hash`. Plaintext is shown to the user **once** at creation time. Widget sends `Authorization: Bearer <token>`. Auth middleware tries cookie first, then bearer.
- **Email allowlist:** `ALLOWED_EMAIL` env var. Google's OAuth only returns the allowed email's identity if you also set up Google's domain restriction; defense in depth, the backend always checks `email == ALLOWED_EMAIL` before creating a `users` row.

## Visual design

- **Three-pane desktop layout:** sidebar (channels + backlog) · today list · timeline. Sunsama-faithful.
- **Two-pane mobile (List / Timeline tab):** sidebar/backlog/etc. behind hamburger; bottom tabs for Today / Week / Backlog / +.
- **Theme:** warm-cream Sunsama-ish palette by default, with a dark theme. Light mode tokens approximate Sunsama's `#f7f6f3` background, `#222` ink, channel dots in muted hues. CSS custom properties drive both themes.
- **Typography:** Inter for body, JetBrains Mono in time displays (timer, timestamps).
- **No custom theming UI** — light/dark toggle in `/settings` only.

## Tech stack

**Backend (Python, `server/`):**
- FastAPI 0.115+, uvicorn
- SQLAlchemy 2.0 async + asyncpg
- Alembic migrations
- Pydantic v2 schemas
- Authlib (Google OAuth), itsdangerous (signed cookies), argon2-cffi (token hashing)
- python-dateutil (RRULE)
- APScheduler (in-process nightly job)
- pytest + httpx + pytest-asyncio

**Frontend (TypeScript, `client/`):**
- React 19, Vite 6, TypeScript strict
- TanStack Router + TanStack Query
- @dnd-kit
- Tailwind CSS + a small `tokens.css`
- `react-markdown` for task notes
- `date-fns`
- vitest + Testing Library

**Widget (`scriptable/`):**
- Single `widget.js` for Scriptable
- Calls `/api/v1/widget/today` with stored bearer token
- Renders small/medium/large from same payload

**Infra:**
- Railway service, single container
- Multi-stage Dockerfile: build client, copy `dist` into Python image
- Railway managed Postgres
- Env: `DATABASE_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `ALLOWED_EMAIL`, `SESSION_SECRET`, `APP_URL`

## Testing strategy

- **Backend:** pytest + httpx with a real Postgres container in CI. Each test gets a transaction that rolls back. Cover: auth flow (cookie + bearer), CRUD endpoints, reorder, recurring expansion (multiple RRULE patterns), focus session lifecycle (including auto-stop and orphan recovery), widget endpoint shape.
- **Frontend:** vitest + Testing Library for components. Smoke test that `<TaskRow>`, `<TaskDetail>`, `<RitualModal>`, `<Timeline>` render and respond to user events. Keep visual/interaction details tested at component level; avoid heavy E2E early.
- **Manual smoke test** of each ritual end-to-end before merging changes that touch them.
- **No browser E2E framework yet** — YAGNI for a single user; revisit if regressions show up.

## Open questions / future work

- **Working hours config** — need a `users.working_hours_start` / `_end` (or a small `user_settings` table) for the planner capacity check. Add when implementing the planner ritual; not in the core schema yet.
- **Compaction job** for `position` if numeric values get pathological — defer until observed.
- **Widget refresh policy** — Scriptable controls refresh cadence; the widget script can hint a desired refresh time. Tune empirically.
- **Time zone handling** — assume single timezone (the user's). Store all timestamps as UTC; render in the user's local zone via the browser. Single `TZ` env var for the server (date math in `recurring.py` and the daily scheduler).
