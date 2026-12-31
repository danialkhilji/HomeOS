# Development Guide

## Setup

You need Python 3.12 and Node.js 24, the versions CI and the Docker images use. For Docker, see [below](#docker-recommended).

### Backend

```bash
conda create -n homeos python=3.12   # first time only
conda activate homeos
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` and passes `/api` requests to the backend on port 8000, so start the backend first.

### Docker (recommended)

Build and run the entire app from your local source:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

`docker-compose.yml` on its own pulls the published release images, so it won't include your local changes. The dev file builds from source and tags the images `homeos-backend:dev` and `homeos-frontend:dev`.

App runs at `http://localhost`. The dev file also publishes the backend on port 8000, so the API docs are at `http://localhost:8000/docs`. The release setup keeps that port closed.

To stop: `docker compose down`

#### Docker without admin access (macOS)

If you don't have admin access to install Docker Desktop, use Colima:

```bash
brew install docker colima docker-compose
mkdir -p ~/.docker/cli-plugins
ln -sf $(brew --prefix)/bin/docker-compose ~/.docker/cli-plugins/docker-compose
colima start
```

Then the Docker command above works as normal. To stop Colima when done: `colima stop`.

## Run Tests

```bash
conda activate homeos
cd backend
pytest tests/ -v              # run all tests
pytest tests/test_health.py   # run a specific test file
pytest tests/ -v --cov=app    # run with coverage report
```

Tests use their own SQLite database and avatar folder in a temporary directory, deleted when the run ends, so your own `homeos.db` is never touched. Each test starts with empty tables.

Frontend component tests use Vitest and React Testing Library in a jsdom environment:

```bash
cd frontend
npm test                      # run all tests once
npx vitest                    # watch mode while you work
```

Test files sit next to the component they cover (`TaskList.test.tsx` next to `TaskList.tsx`). Mock the functions in `src/api/` with `vi.mock` instead of calling the backend.

## Checks Before Pushing

These are the checks CI runs on every pull request into `develop` or `main`:

```bash
cd backend
pytest tests/          # backend tests
ruff check app/        # backend lint
cd ../frontend
npx tsc -b             # type check
npm test               # component tests
npm run build          # production build
```

To run them on every `git push`, put them in `.git/hooks/pre-push` below the lines `#!/bin/sh` and `set -e`, then run `chmod +x .git/hooks/pre-push`. A failing check then blocks the push.

## Releasing a New Version

When you're ready to release a new version:

1. Update the version number in all 6 places:
   - `backend/app/core/config.py` — `VERSION` (e.g. `"1.4"`)
   - `backend/pyproject.toml` — `version` (e.g. `"1.4.0"`)
   - `backend/tests/test_health.py` — version assertion (e.g. `"1.4"`)
   - `frontend/package.json` — `version` (e.g. `"1.4.0"`)
   - `frontend/package-lock.json` — the two `version` lines at the top (e.g. `"1.4.0"`). Edit them by hand, because `npm install` can add unrelated changes
   - `frontend/src/features/settings/SettingsPage.tsx` — display text (e.g. `HomeOS v1.4`)

2. Update `CHANGELOG.md` with what changed in this version, and run `npm audit` in `frontend/`. Fix anything it reports before releasing

3. Commit, push, and merge `develop` into `main`

4. Publish a GitHub release from `main`. This creates the tag and starts the "Publish Docker images" workflow. Pushing a tag on its own does not. The release notes are the version's section of the CHANGELOG:
```bash
git checkout main && git pull
awk '/^## v1.4/{f=1;next} /^---/{if(f)exit} f' CHANGELOG.md > /tmp/release-notes.md
gh release create v1.4 --target main --title "v1.4" --notes-file /tmp/release-notes.md
```
Or on GitHub: Releases → Draft a new release → type the new tag (e.g. `v1.4`), target `main`, add notes, Publish.

5. Check the "Publish Docker images" run in the Actions tab (a few minutes). The first time, set the `homeos-backend` and `homeos-frontend` packages to public in their package settings.

6. Merge `main` back into `develop`, so `develop` doesn't show "1 commit behind main" (the release PR's merge commit only exists on `main`):
```bash
git switch develop && git pull
git merge origin/main
git push
```

To check the Docker workflow still works without publishing anything, for example after changing it, open Actions → Publish Docker images → Run workflow. It builds both images exactly like a release but uploads nothing.

Version format is two numbers (e.g. v1.0, v1.1, v1.4). Bump the second number for new features, use a third number for bug fixes if needed (e.g. v1.4.1).

## Project Structure

```
HomeOS/
├── backend/          # FastAPI application
│   ├── app/
│   │   ├── api/v1/   # Versioned API routes
│   │   ├── core/     # Config, database, scheduler, logging, exceptions
│   │   └── modules/  # Feature modules (members, tasks, shopping, notes, calendar, bins, prayer, weather, shifts, cleanup)
│   ├── migrations/   # Alembic database migrations
│   └── tests/
├── frontend/         # React application
│   └── src/
│       ├── api/       # API client functions
│       ├── components/# Shared UI components (Button, Card, Modal, icons)
│       ├── features/  # Feature pages (dashboard, tasks, shopping, notes, calendar, settings)
│       ├── hooks/     # TanStack Query hooks
│       ├── layouts/   # App shell and navigation
│       └── types/     # Shared TypeScript types
├── scripts/          # Backup and utility scripts
└── CHANGELOG.md      # Release history
```
