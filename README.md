# LayZ

Keeps your Mac active, and you "Available" in Teams, while you work away from the keyboard:
reading, thinking or in a meeting. It glides the mouse around the middle of the screen and
clicks the empty sides of its own page. You start, pause and stop it from its control panel on
the Mac. Optionally, you also control it from your phone through a Telegram bot that only
answers you.

For Macs with Apple silicon, for now. Website, manuals and download:
<https://ebsulz.github.io/LayZ_App/> (in Portuguese). Use LayZ within your company's rules.

## Install

1. Download `LayZ.dmg` from the [latest release](https://github.com/EBSulz/LayZ_App/releases/latest)
   and drag LayZ into Applications.
2. Open it. LayZ is free and not signed with a paid Apple certificate, so the first time macOS
   says it could not verify the app: open *System Settings → Privacy & Security* and press
   **Open Anyway**.
3. The control panel opens in your browser. Press **Liberar** (Allow) on its warning to grant
   **Accessibility** (to move the mouse and click) and **Input Monitoring** (for the ESC key),
   then quit and reopen LayZ.

Settings live in `~/Library/Application Support/LayZ/.env`, the log in
`~/Library/Logs/LayZ/layz.log`. A new version is a new download; macOS may ask for the
permissions again. Step by step, with pictures (Portuguese): [install guide](docs/LayZ-Install-PT.pdf).

## Use

The site is in Portuguese and has three tabs: **Início** (what LayZ is), **Painel** (the control
panel) and **Manuais** (the manuals, also as PDF). On the Painel, edit the settings and press
**Iniciar** (Start), with the Mac unlocked. It also pauses, resumes and stops LayZ, and shows
its status and log; status, errors and log stay in English. Settings saved while LayZ runs apply
from the next Start. The panel refuses to start after the day's stop time. **Sair do LayZ**
(Quit) on the panel, or Quit from the Dock, closes LayZ; clicking LayZ in the Dock opens the
panel again.

For phone control, follow the Telegram guide: [English](docs/LayZ-Telegram-setup-EN.pdf),
[Português](docs/LayZ-Telegram-setup-PT.pdf). In short: create a bot with **@BotFather**
(`/newbot`), paste its token on the panel, press **Conectar Telegram** (Connect Telegram) and
tap **Start** in Telegram; LayZ saves your chat id by itself.

With Telegram set up, the bot sends you a "LayZ started" message and takes these commands:

| Telegram command | What it does |
|---|---|
| `/pause` | Stops moving the mouse. The Mac starts counting idle time. |
| `/resume` | Moves the mouse again. Refused if the screen is already locked. |
| `/status` | Running or paused, since when, and the auto-stop time. |
| `/stop` | Quits LayZ. |

LayZ also stops when you press **ESC** on the Mac, push the mouse into a screen corner, or the
auto-stop time comes (by default a random minute between 18:00 and 18:29, Lisbon time; see
`.env.example`). With Telegram, it tells you whenever it stops.

**The screen stays unlocked while LayZ runs, paused or not.** LayZ runs macOS `caffeinate -d`
until it stops, which holds off the idle screen saver and lock. Once LayZ stops, the normal
idle lock applies again. If the screen does get locked (you lock it yourself, say), `/resume` is refused: no app can unlock a Mac.

While paused, Teams still shows you as Away after its own idle time.

### Clicks

LayZ also clicks, by default about 200 times an hour (`LAYZ_CLICKS_PER_HOUR`,
0 to 600; 0 turns clicks off). The gap between clicks follows a normal distribution around the
average (for 200 an hour: 18 s, give or take about 5 s), so the pace is never even.

It only clicks the empty sides of the Painel page, below the top bar, so **leave the Painel open
and in front, at 100% zoom**. The page measures its empty sides itself, so they follow the
monitor and window size. Before each click LayZ checks with macOS that the LayZ window is the front one at that point,
and after it the page confirms the click landed. When it is not safe (tab hidden, another window
on top, window too narrow, other zoom) LayZ skips the click and says why on the page; it clicks
again once the page is back. If a click ever misses the page, LayZ turns clicks off until the
next Start.

## Development

Needs [uv](https://docs.astral.sh/uv/). Run from source with `make install`, then `make ui`
(the site at <http://localhost:8765>, settings in `./.env`; `cp .env.example .env` to start) or
`make run` (terminal only: reads `.env` as it is, never clicks, ESC or Ctrl+C quits). From
source, macOS asks for the permissions for your terminal app instead of LayZ.app. Terminal
only with Telegram? Send your bot a message, run `make chat-id` and copy the line it prints into
`.env`.

| Command | Runs |
|---|---|
| `make ui` / `make run` | LayZ from source, with or without the site |
| `make test` | Unit tests (no Telegram or mouse needed) |
| `make lint` / `make format-check` | Ruff |
| `make format` | Formats the code |
| `make docs-pdf` | Renders the manuals in `docs/manuals/` to PDF in `docs/` (needs Google Chrome). Run it after editing a manual |
| `make app` / `make dmg` | Builds `dist/LayZ.app` and the download `dist/LayZ.dmg` (Apple silicon) |
| `make site` | Exports the public website to `build/site` |

**Releasing:** bump `version` in `pyproject.toml`, merge to `main`, then push a matching tag
(`git tag v0.1.0 && git push origin v0.1.0`). GitHub Actions builds `LayZ.dmg` and publishes the
release; every push to `main` also publishes the website to GitHub Pages (Settings → Pages →
Source: GitHub Actions).

## License

[MIT](LICENSE).

## Roadmap

- The bot warns you while paused, a couple of minutes before the screen locks.
- Windows support.
