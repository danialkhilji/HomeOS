# HomeOS

A self-hosted family dashboard for a kitchen touchscreen. Chores, shopping lists, notes, calendar, prayer times and bin collections on one shared screen, running on a spare computer at home.

Built for our own family kitchen, where it runs every day on an old laptop and a tablet.

<!-- Demo GIF goes here once recorded; it replaces the screenshot below -->
<p align="center">
  <img src="docs/screenshots/dashboard.jpeg" width="420" alt="HomeOS dashboard with weather, calendar, prayer times and bin collection" />
</p>

## Features

- **Dashboard** with weather, calendar, prayer times, bin collection, tasks, shopping and notes on one screen, refreshing on its own
- **Chores** you can assign to family members, repeat daily, weekly or monthly, rotate each week, and set reminders for
- **Shopping lists** grouped by store, with quick-add buttons and drag to reorder
- **Calendar** showing each day's tasks, plus yearly birthdays and an upcoming birthdays card
- **Notes** shared by everyone in the house
- **Prayer times** using the calculation method for your location, with Hanafi or Standard Asr, per-prayer adjustments and the Hijri date
- **Bin collection** for weekly or alternating bins. Tap a bin once it's out and it shows on every screen.
- **Shift schedule** (optional) from a rota app or calendar link: who's working this week at a glance, plus a full rota calendar
- **Phone access** by adding it to your home screen, and from outside the house with Tailscale
- **Touch-first design** with big buttons, long-press to edit, pull to refresh and swipe through the calendar

## Why HomeOS

- Free, with no subscription and no account to sign up for
- Your tasks, lists, notes and birthdays stay on your own machine. The only outside calls are for weather ([Open-Meteo](https://open-meteo.com)) and prayer times ([AlAdhan](https://aladhan.com/prayer-times-api)), which send your coordinates. If you turn on the shift schedule, HomeOS also downloads that one calendar link.
- No API keys to set up
- Runs on hardware you probably already have
- A self-hosted alternative to Skylight and DAKboard

## Screenshots

<p align="center">
  <img src="docs/screenshots/dashboard-scrolled.jpeg" width="380" alt="Dashboard scrolled to tasks, shopping list and notes" />
  <img src="docs/screenshots/calendar.jpeg" width="380" alt="Calendar" />
</p>

<p align="center">
  <img src="docs/screenshots/tasks.jpeg" width="380" alt="Tasks" />
  <img src="docs/screenshots/shopping.jpeg" width="380" alt="Shopping" />
</p>

<p align="center">
  <img src="docs/screenshots/settings.jpeg" width="380" alt="Settings with household members and stores" />
  <img src="docs/screenshots/settings-prayer.jpeg" width="380" alt="Prayer time settings with calculation method, Asr school and per-prayer adjustments" />
</p>

<p align="center">
  <img src="docs/screenshots/settings-1.jpeg" width="380" alt="Bin collection settings" />
  <img src="docs/screenshots/settings-2.jpeg" width="380" alt="Quick-add items settings" />
</p>

## What You Need

- A computer that stays on at home and runs Docker, such as an old laptop, a mini PC with Linux or a 64-bit Raspberry Pi
- A touchscreen or tablet for the display, opening HomeOS in its browser
- Optionally, phones for checking lists on the go

## Quick Start

```bash
git clone https://github.com/danialkhilji/HomeOS.git
cd HomeOS
cp .env.example .env
```

Edit `.env` and set `WEATHER_LATITUDE`, `WEATHER_LONGITUDE` and `TIMEZONE` for your home, then start it. Docker downloads ready-made images, so there's nothing to build:

```bash
docker compose up -d
```

Open `http://localhost` on the same machine, or the machine's IP address from a tablet or phone on your Wi-Fi. The [Deployment Guide](docs/DEPLOYMENT.md) covers updating, auto-start, phone access and backups.

## Security

HomeOS has no login. Anyone who can open it can see and change everything, so:

- Keep it on your home Wi-Fi, and use [Tailscale](docs/DEPLOYMENT.md#remote-access-with-tailscale) to reach it from outside the house
- Never open it to the internet with port forwarding or a public reverse proxy

## Tech Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, SQLite
- **Infrastructure:** Docker, Docker Compose

## Contributing

Bug reports, ideas and pull requests are welcome. See [Contributing](CONTRIBUTING.md) to get started. If HomeOS is useful in your home, a star on GitHub helps other families find it.

## Documentation

- [Deployment Guide](docs/DEPLOYMENT.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## License

MIT
