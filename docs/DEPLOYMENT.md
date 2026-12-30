# Production Deployment

Deploy HomeOS on a dedicated Linux machine (Mini PC, old laptop, etc.).

## Prerequisites

- Linux with Docker and Docker Compose installed
- Git installed

## Security

HomeOS has no accounts or passwords. Anyone who can reach it can read and change tasks, lists, notes, birthdays and settings.

- Only the app on port 80 is published. The backend API is reachable only through it, and other websites can't call it from your browser.
- Keep HomeOS on your home network. To use it away from home, use [Tailscale](#remote-access-with-tailscale), which doesn't open any ports on your router.
- Don't port-forward port 80 or put HomeOS behind a public reverse proxy. If you need it on the internet, put it behind a reverse proxy that requires a login.

## First-time setup

```bash
git clone https://github.com/danialkhilji/HomeOS.git
cd HomeOS
cp .env.example .env
```

Edit `.env` and set your location coordinates. These are used for both weather and prayer times:

```
WEATHER_LATITUDE=your_latitude
WEATHER_LONGITUDE=your_longitude
```

To find your coordinates, search your city name on Google Maps and copy the latitude/longitude from the URL.

Set your time zone too. It decides when the daily and weekly task resets run, and what counts as today for birthdays and bin collections:

```
TIMEZONE=Europe/London
```

Use a name from the [tz database list](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones), such as `America/New_York` or `Asia/Karachi`. If it's left out, HomeOS uses `Europe/London`. If it's misspelled, the backend won't start, and `docker compose logs backend` shows a time zone error. Once it's running, the "Starting HomeOS" log line shows the time zone in use.

### Prayer Times

Prayer times are fetched from the [Aladhan API](https://aladhan.com/prayer-times-api) for your coordinates. Adjust them under **Settings → Prayer Times**:

- **Calculation method** — defaults to Auto, which uses the nearest authority for your location (for example ISNA in North America, Muslim World League in the UK). Pick a specific method if your mosque uses a different one.
- **Asr calculation** — Standard (Shafi, Maliki, Hanbali) or Hanafi, which gives a later Asr time.
- **Adjust times** — add or subtract minutes per prayer to match your local mosque's timetable.

Times refresh automatically at 1am daily and straight away when you change a setting. The current prayer is highlighted on the dashboard using your location's time zone. These are calculated astronomical times, so they may differ by a few minutes from your local mosque's posted times.

### Start HomeOS

Start the app in the background. Docker downloads the ready-made images for your machine (Intel/AMD or 64-bit ARM such as a Raspberry Pi), so there's nothing to build:

```bash
docker compose up -d
```

Open `http://localhost` in a browser. To access from other devices on the same network, use the machine's IP address.

## Optional: Shift Schedule

HomeOS can show someone's shifts on the dashboard from a calendar link (ICS or webcal), such as the calendar sync link in a rota app or a shared Google or Outlook calendar. Add these to `.env` and restart with `docker compose up -d`:

```
SHIFT_CALENDAR_URL=https://example.com/your-calendar.ics
SHIFT_CALENDAR_TITLE=Shifts
```

The card starts with today in one line, such as "At work · home around 8pm", "Working tonight from 10pm" or "Home today · next shift tomorrow at 10am". A night shift still running from the night before counts as "At work" until it ends. Below that is a list of the rest of the week in plain words, like "Thu 31 Dec · Day shift · 10am – 6pm", one line per day with "Off" on days without a shift. **See full rota** opens a month calendar of every published shift, with the next weekend off and the next leave at the top; tap a day for its details. Shifts are described as morning, day, evening, night or leave from their names, so this works with most rota apps, and their times are shown in your `TIMEZONE`. HomeOS checks the link every hour, and straight away when you pull down on the dashboard (at most once a minute). It keeps the last copy if the calendar can't be reached. Rota apps often update their calendar links only every few hours, so changes can take a while to appear.

The link works like a password to the calendar. It stays in `.env` on your server, only the backend fetches it, and it never appears in the app, the API or the logs. Leave `SHIFT_CALENDAR_URL` out and the card stays hidden.

## Updating to latest version

```bash
cd HomeOS
git pull
docker compose pull
docker compose up -d
```

`git pull` picks up any changes to the Compose file and docs, `docker compose pull` downloads the latest images, and `docker compose up -d` restarts anything that changed. Your data (members, tasks, shopping lists, notes, birthdays and settings) is stored on a Docker volume and is preserved across updates.

To build from source instead of using the published images, add the development Compose file:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build -d
```

## Auto-start after reboot

To ensure HomeOS starts automatically when the machine restarts:

```bash
sudo systemctl enable docker
```

This makes Docker start on boot. The containers auto-start with Docker because they're configured with `restart: unless-stopped`. No need to run `docker compose up` again after a reboot.

To verify Docker is running after a restart:

```bash
sudo systemctl status docker
```

## Remote Access with Tailscale

Access HomeOS from your phone outside your home WiFi using Tailscale (free VPN).

**On the Linux laptop (HomeOS server):**

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

Note the Tailscale IP shown (e.g. `100.x.x.x`).

**On your phone:**

1. Install Tailscale from App Store (iPhone) or Play Store (Android)
2. Sign in with the same account used on the Linux laptop
3. Open `http://100.x.x.x` in your phone browser (use the Tailscale IP from above)

Tailscale runs in the background — once set up, your phone can reach HomeOS from anywhere without opening ports or exposing your home network.

## Install on Phone (Add to Home Screen)

HomeOS is a PWA — it can be installed on your phone's home screen like a native app.

**iPhone (Safari):**

1. Open HomeOS in Safari (use your home WiFi IP or Tailscale IP)
2. Tap the Share button (square with arrow)
3. Scroll down and tap "Add to Home Screen"
4. Tap "Add"

**Android (Chrome):**

1. Open HomeOS in Chrome
2. Tap the three-dot menu
3. Tap "Add to Home screen" or "Install app"
4. Tap "Add"

The app opens fullscreen without a browser address bar, with the HomeOS icon on your home screen.

## Useful commands

```bash
docker compose up -d            # start in background
docker compose pull             # download the latest images
docker compose down             # stop
docker compose logs -f          # view live logs
docker compose ps               # check container status
```

## Database Backups

Run the backup script manually:

```bash
cd HomeOS
./scripts/backup.sh
```

Backups are saved to `~/homeos-backups/` with timestamps: the database (e.g. `homeos-2026-08-09.db`) and, once anyone has added a photo, member photos (e.g. `homeos-avatars-2026-08-09.tar.gz`). The backend must be running. Backups older than 7 days are automatically deleted.

To schedule daily backups at 3am on the Linux machine:

```bash
crontab -e
# Add this line (adjust the path to your HomeOS directory):
0 3 * * * cd /path/to/HomeOS && ./scripts/backup.sh >> ~/homeos-backups/backup.log 2>&1
```
