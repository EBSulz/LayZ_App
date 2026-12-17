# LayZ

Keeps your Mac active, and you "Available" in Teams, by gliding the mouse around the middle of
the screen. You start, pause and stop it from its page on the Mac. Optionally, you also control
it from your phone through a Telegram bot that only answers you.

macOS only for now. It can also click, but only on the empty sides of its own page.

## Setup

1. **Install:** `make install` (needs [uv](https://docs.astral.sh/uv/)).
2. **Allow macOS permissions:** in *System Settings → Privacy & Security*, allow your terminal
   (Terminal, iTerm or VS Code) under **Accessibility** (to move the mouse) and
   **Input Monitoring** (for the ESC key). Restart the terminal afterwards.

That is enough to use LayZ from the Mac. For phone control, also set up Telegram:

3. **Create the bot:** in Telegram, open **@BotFather**, send `/newbot` and follow the steps.
   It gives you a token. Step-by-step guide with pictures, on a phone or a computer:
   [English](docs/LayZ-Telegram-setup-EN.pdf), [Português](docs/LayZ-Telegram-setup-PT.pdf).
4. **Configure:** `cp .env.example .env` and paste the token into `TELEGRAM_BOT_TOKEN`, or
   paste it in the page from `make ui` (see [Use](#use)).
5. **Connect your chat:** on the control panel from `make ui`, press **Conectar Telegram**
   (Connect Telegram), open the link or QR code it shows and tap **Start** in Telegram. LayZ saves your chat id by itself.
   Terminal only? Send any message to your bot, run `make chat-id` and copy the line it prints
   into `.env`.

## Use

Start it while the Mac is unlocked, in one of two ways:

- **From the site:** `make ui`, then open <http://localhost:8765>. The site is in Portuguese
  and has three tabs: **Início** (what LayZ is), **Painel** (the control panel) and **Manuais**
  (the manuals, also as PDF). On the Painel, edit the settings (they are saved to `.env`) and
  press **Iniciar** (Start). It also pauses, resumes and stops LayZ, and shows its status and
  log; status, errors and log stay in English. Settings saved while LayZ runs apply from the next Start. The page
  refuses to start after the day's stop time. Ctrl+C in the terminal quits LayZ and the page.
- **From the terminal:** `make run`, which reads `.env` as it is.

With Telegram set up, the bot sends you a "LayZ started" message and takes these commands:

| Telegram command | What it does |
|---|---|
| `/pause` | Stops moving the mouse. The Mac starts counting idle time. |
| `/resume` | Moves the mouse again. Refused if the screen is already locked. |
| `/status` | Running or paused, since when, and the auto-stop time. |
| `/stop` | Quits LayZ. |

LayZ also stops when you press **ESC** on the Mac, push the mouse into a screen corner, or the
auto-stop time comes (by default a random minute between 18:00 and 18:29, Lisbon time; see
`.env.example`). With Telegram, it tells you whenever it stops. Started with `make run` after the
auto-stop time, it stops at once.

**The screen stays unlocked while LayZ runs, paused or not.** LayZ runs macOS `caffeinate -d`
until it stops, which holds off the idle screen saver and lock, even one set by your company's
device management. Once LayZ stops, the normal idle lock applies again. If the screen does get
locked (you lock it yourself, say), `/resume` is refused: no app can unlock a Mac.

While paused, Teams still shows you as Away after its own idle time.

### Clicks

Started from the page, LayZ also clicks, by default about 200 times an hour (`LAYZ_CLICKS_PER_HOUR`,
0 to 600; 0 turns clicks off). The gap between clicks follows a normal distribution around the
average (for 200 an hour: 18 s, give or take about 5 s), so the pace is never even.

It only clicks the empty sides of the Painel page, below the top bar, so **leave the Painel open
and in front, at 100% zoom**. The page measures its empty sides itself, so they follow the monitor and window size.
Before each click LayZ checks with macOS that the LayZ window is the front one at that point,
and after it the page confirms the click landed. When it is not safe (tab hidden, another window
on top, window too narrow, other zoom) LayZ skips the click and says why on the page; it clicks
again once the page is back. If a click ever misses the page, LayZ turns clicks off until the
next Start. `make run` never clicks.

## Development

| Command | Runs |
|---|---|
| `make test` | Unit tests (no Telegram or mouse needed) |
| `make lint` / `make format-check` | Ruff |
| `make format` | Formats the code |
| `make docs-pdf` | Renders the manuals in `docs/manuals/` to PDF in `docs/` (needs Google Chrome). Run it after editing a manual |

## Roadmap

- The bot warns you while paused, a couple of minutes before the screen locks.
- Windows support.
