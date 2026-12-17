# LayZ

Keeps your Mac active, and you "Available" in Teams, by gliding the mouse around the middle of
the screen. You pause, resume and stop it from your phone through a Telegram bot that only
answers you.

macOS only for now. It moves the mouse but never clicks.

## Setup

1. **Install:** `make install` (needs [uv](https://docs.astral.sh/uv/)).
2. **Create the bot:** in Telegram, open **@BotFather**, send `/newbot` and follow the steps.
   It gives you a token.
3. **Configure:** `cp .env.example .env` and paste the token into `TELEGRAM_BOT_TOKEN`.
4. **Find your chat id:** send any message to your new bot, then run `make chat-id` and copy
   the line it prints into `.env`.
5. **Allow macOS permissions:** in *System Settings → Privacy & Security*, allow your terminal
   (Terminal, iTerm or VS Code) under **Accessibility** (to move the mouse) and
   **Input Monitoring** (for the ESC key). Restart the terminal afterwards.

## Use

Start it with `make run` while the Mac is unlocked. The bot sends you a "LayZ started" message.

| Telegram command | What it does |
|---|---|
| `/pause` | Stops moving the mouse. The Mac starts counting idle time. |
| `/resume` | Moves the mouse again. Refused if the screen is already locked. |
| `/status` | Running or paused, since when, and the auto-stop time. |
| `/stop` | Quits LayZ. |

LayZ also stops when you press **ESC** on the Mac, push the mouse into a screen corner, or the
auto-stop time comes (by default a random minute between 18:00 and 18:29, Lisbon time; see
`.env.example`). It tells you on Telegram whenever it stops. Started after the auto-stop time,
it stops at once.

**The screen stays unlocked while LayZ runs, paused or not.** LayZ runs macOS `caffeinate -d`
until it stops, which holds off the idle screen saver and lock, even one set by your company's
device management. Once LayZ stops, the normal idle lock applies again. If the screen does get
locked (you lock it yourself, say), `/resume` is refused: no app can unlock a Mac.

While paused, Teams still shows you as Away after its own idle time.

## Development

| Command | Runs |
|---|---|
| `make test` | Unit tests (no Telegram or mouse needed) |
| `make lint` / `make format-check` | Ruff |
| `make format` | Formats the code |

## Roadmap

- Clicks, inside an area you drag and resize on the screen.
- The bot warns you while paused, a couple of minutes before the screen locks.
- Windows support.
