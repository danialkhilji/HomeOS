# Changelog

## v1.8

### New
- Optional shift schedule card from a calendar link (ICS or webcal), such as a rota app's calendar sync link: today in one line ("At work · home around 8pm"), the rest of the week one line per day, and a full rota calendar with the next weekend off and the next leave. It stays hidden unless `SHIFT_CALENDAR_URL` is set, and the link stays on the server

### Improvements
- Hold − or + under Settings → Prayer Times to keep adjusting a time, instead of tapping once per minute (thanks @Abdullah-5603)
- `scripts/backup.sh` now backs up member photos too, takes a consistent copy of the database with SQLite's backup API, and stops if a step fails. `HOMEOS_BACKUP_DIR` changes where backups go
- The Development Guide lists the checks CI runs, and CONTRIBUTING.md uses `npx tsc -b`

### Bug Fixes
- Weekly and monthly chores now reset on the local day. In UK summer time, and all year in time zones ahead of UTC, weekly chores didn't reset
- Editing a note now saves a changed author
- The calendar day view refreshes when a task changes
- Birthdays on dates that don't exist, such as 31 April, are rejected, and 29 February birthdays show on the 28th in other years

### Security
- Frontend dependencies updated: vite (critical, affects the dev server when started with `--host`), axios and react-router (high). `npm audit` now reports no vulnerabilities
- Local `.env` files are kept out of Docker builds, and request logging no longer writes URLs (including your coordinates) to the logs

### Tests
- Tests no longer call the real weather and prayer APIs
- 286 backend tests

### Infrastructure
- Removed the unused `zustand` dependency

### Upgrading
- Run `git pull` as well as `docker compose pull` and `docker compose up -d`: the Compose file now passes the shift settings
- To show shifts, add `SHIFT_CALENDAR_URL` (and optionally `SHIFT_CALENDAR_TITLE`) to `.env`, as described in the Deployment Guide

---

## v1.7

### Security
- The backend API is no longer published on port 8000 and no longer allows every website through CORS. It's reachable only through the app on port 80
- README and Deployment Guide explain that HomeOS has no login, so it should stay on your home network or Tailscale

### Bug Fixes
- Phone photos over 1 MB failed to upload as avatars because of nginx's default upload limit. The limit is now 6 MB, and the backend still caps avatars at 5 MB

### Improvements
- README screenshots refreshed with a demo household, plus a new Prayer Times settings screenshot
- `.env.example` trimmed to the settings Docker users set: coordinates and time zone
- CONTRIBUTING.md now says to branch from `develop`

### Tests
- Backend tests use a temporary database and avatar folder, so running them no longer wipes your local `homeos.db` or avatars
- 209 backend tests

### Infrastructure
- GitHub Actions and the frontend build moved to Node 24 — Node 20 is deprecated on GitHub Actions and Node 22 reaches end of life in April 2027
- Docker actions updated to setup-qemu v4, setup-buildx v4, login v4 and build-push v7, and `setup-python` to v7
- "Publish Docker images" has a Run workflow button for a build-only practice run that uploads nothing
- CI runs on pull requests into `develop`

### Upgrading
- Port 8000 is no longer published. If you called the API directly on `http://<server>:8000`, use `http://<server>/api/...` instead
- Update as usual with `git pull`, `docker compose pull` and `docker compose up -d`

---

## v1.6

### New Features
- Prayer settings in Settings — calculation method (Auto picks the nearest authority for your location), Standard or Hanafi Asr, and per-prayer adjustments of up to ±60 minutes
- Ready-made Docker images for Intel/AMD and 64-bit ARM (such as a Raspberry Pi), published with each release, so `docker compose up -d` downloads instead of building
- Time zone set from `TIMEZONE` in `.env` instead of being fixed to London

### Improvements
- Prayer times update straight away when settings change, and the current prayer is highlighted in your location's time zone
- A failed prayer times fetch is retried on the next request instead of waiting for the 1am refresh
- Caramel app icon and theme colour to match the warm ivory theme
- README rewritten with a feature list, Why HomeOS and What You Need sections
- Startup log shows the time zone in use
- `docker-compose.dev.yml` for building from source

### Bug Fixes
- Quick Start failed because the placeholder coordinates in `.env.example` stopped the backend starting
- Default longitude in `docker-compose.yml` pointed east of London (`0.1278` instead of `-0.1278`)
- Manifest listed the app icon as 240×240 when it is 192×192

### Tests
- 209 backend tests (up from 191)
- Added 17 prayer tests (settings, validation, request building, time zone, retry) and a check that every `.env.example` key is a known setting

### Infrastructure
- "Publish Docker images" workflow runs on every published GitHub release
- `tzdata` listed in the backend Dockerfile
- Frontend website built once for all platforms instead of under emulation

### Upgrading
- Prayer times now default to Auto. If you relied on the old fixed settings, set Moonsighting Committee, Hanafi, Dhuhr +5, Maghrib +5 and Isha +24 under Settings → Prayer Times
- Switch to the published images with `git pull`, `docker compose pull` and `docker compose up -d`. Your data stays on the same volume

---

## v1.5

### New Features
- Bin collection card on the dashboard, below prayer times — shows the next collection date and its bins, and a preview of the following collection
- Upcoming collections modal listing the next 6 collections
- Tap a bin tile once it's outside — it greys out on every device until that collection has passed
- Bin Collection settings — collection day, add/edit/delete bins with name, colour, icon and schedule (every week, this week or next week, alternating after that)
- Custom SVG wheelie bin icons for general waste, garden waste, glass/cans/plastics, paper/card and food waste

### Improvements
- Replaced placeholder clone URL in README and deployment guide
- Stopped tracking `tsconfig.node.tsbuildinfo` build artifact

---

## v1.4

### New Features
- Warm ivory theme — beige/cream/espresso/caramel palette across all pages
- Dark floating nav bar with rounded corners and caramel active state
- Custom SVG prayer time icons (orange sun, brown moon) replacing emoji
- Day/night weather detection with night sky variants (stars and dark gradients)
- Member avatars — upload profile photos via Settings, displayed across all pages
- Reusable MemberDot component with avatar/colour-dot fallback
- Toggle for older purchased items on shopping page (matching tasks page)
- Contributing guide with branch workflow and code conventions

### Improvements
- Unified add/edit modals — merged 10 modals into 5 (TaskModal, ShoppingItemModal, NoteModal, MemberModal, StoreModal)
- Extracted shared components: GripIcon, ColourPicker, calendarUtils, MemberDot
- Extracted shared constants: INPUT_STYLE, TAP_SPRING, PRESET_COLOURS
- Extracted backend utilities: verify_member_exists, reorder_items, ReorderRequest, scheduler job helper
- Deduplicated Create/Update schemas using type aliases
- Fixed members router to use service layer instead of raw queries
- Simplified quick-add modal to single input with emoji auto-detection
- Split README into concise landing page + deployment/development guides
- Standardized modal state naming across all pages
- Warm weather animation gradients replacing cool blue/grey tones
- Reduced prayer time text size on mobile for cleaner layout
- Hide 0% rain chance from weather card
- Renamed "Family Notes" to "Notes" on dashboard
- Added pip/npm caching and ruff lint job to CI pipeline

### Bug Fixes
- Fixed rotation resetting non-recurring completed tasks
- Fixed cleanup using created_at instead of purchased_at for shopping items
- Fixed calendar showing wrong month name for selected date
- Fixed Feb 29 birthday crash in non-leap years
- Fixed stale closure in calendar swipe navigation
- Fixed always-true condition in tasks-by-date weekly filter
- Fixed birthday create/delete not refreshing calendar view
- Tuned Isha prayer time (+24 min) to match Masjid-e-Salaam timetable

### Tests
- 135 backend tests (up from 126)
- Added 9 avatar tests (upload, serve, delete, cascade, resize, invalid type, not found)

### Infrastructure
- Added tsbuildinfo to gitignore
- Updated pyproject.toml version to 1.4.0
- Zero ruff lint errors

---

## v1.3

### New Features
- Dashboard calendar with expandable modal, month/year dropdowns, swipe navigation, and date selection
- Task reminders with date/time picker and overdue highlighting on dashboard
- Recurring tasks (daily/weekly/monthly) with automatic reset via APScheduler
- Calendar-task integration — select any date to see its tasks
- Birthday tracking via calendar — add birthdays for anyone, yearly repeat, upcoming birthdays card on dashboard
- Calendar as core system — unified /api/v1/calendar/by-date endpoint returning tasks and birthdays
- Animated weather card backgrounds (sunny, cloudy, rainy, snowy, stormy, windy) with CSS keyframes
- Enhanced weather data — feels like, rain chance, daily high/low from Open-Meteo
- Mobile app via PWA + Tailscale — responsive UI, installable on phone, remote access
- Custom app icon (Figma-designed HomeOS icon)
- Quick-add shopping items with emoji buttons and custom items in Settings

### Improvements
- Removed dark mode (unused by family)
- Auto-scroll focused input into view when keyboard opens in modals
- Weather card vertically and horizontally centred
- Responsive font sizes (14px phone, 18px tablet)
- Calendar grid stays fixed while tasks/birthdays scroll independently
- Add Birthday and Today buttons always visible at bottom of calendar

### Infrastructure
- Moved birthdays module into calendar module
- Moved calendar components to features/calendar/ folder
- Moved project docs to private KnowledgeBase repo
- 119 backend tests total

---

## v1.2

### New Features
- Store-based shopping lists — create stores (Aldi, Tesco, etc.) in Settings and assign shopping items to specific stores
- Shopping page groups items by store with section headers and colour dots
- Dashboard shopping card shows per-store unpurchased counts when stores exist
- Drag-and-drop reorder for tasks and shopping items using grip handle
- MIT license added

### Improvements
- Purchased items now visible on dashboard shopping card with checkmark and strikethrough
- Fixed Islamic calendar date disappearing on page refresh
- Fixed bottom navigation icon spacing
- Store colour dot and name shown on shopping item rows

### Tests
- 82 backend tests (up from 64)
- Added 14 store tests (CRUD, shopping-store integration, cascade, toggle keeps store)
- Added 4 reorder tests (tasks, shopping, invalid IDs, empty list)

---

## v1.1

### New Features
- Prayer times from Aladhan API tuned to match Masjid-e-Salaam Preston timetable
- Islamic (Hijri) calendar date displayed in the header
- Long-press edit for tasks, shopping items, notes, and members
- Task and shopping item toggle directly from dashboard cards
- Pull-to-refresh on dashboard for weather, prayer times, and all cards
- Database backup script with 7-day retention

### Improvements
- Press animations on all interactive elements (buttons, list rows, navigation icons)
- GitHub Actions CI pipeline running backend tests and frontend build on every push
- Pre-push git hook running pytest, tsc, and build before allowing push
- Version number displayed in Settings page
- Auto-start after reboot instructions for production deployment
- Docker timezone set to Europe/London for correct prayer time highlighting

### Tests
- 64 backend tests (up from 49)
- Added tests for member update, weather, prayer times, validation, and cross-module flows

---

## v1.0

### Features
- Household members management (add, delete) with colour coding
- Task management with member assignment and completion toggle
- Weekly task rotation via APScheduler (every Monday at midnight)
- Shared shopping list with purchased toggle and sort ordering
- Family notes with member authorship
- Live weather from Open-Meteo API with 30-minute cache
- Dashboard with weather, tasks, shopping, and notes cards
- 5-minute auto-refresh on dashboard
- Dark/light theme with toggle in Settings
- Touch-friendly UI with 48px tap targets and bottom navigation
- SVG navigation icons with page transitions

### Infrastructure
- FastAPI backend with SQLAlchemy and SQLite
- React frontend with TypeScript, Tailwind CSS, and TanStack Query
- Docker deployment with nginx proxy, health checks, gzip compression, and memory limits
- Alembic database migrations
- Production-ready docker-compose with data persistence