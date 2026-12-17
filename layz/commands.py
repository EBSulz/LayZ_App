from layz.controller import Controller

HELP = (
    "LayZ commands:\n"
    "/pause - stop moving the mouse for now\n"
    "/resume - move it again (the screen must be unlocked)\n"
    "/status - show the current state\n"
    "/stop - quit LayZ"
)


def handle_command(controller: Controller, text: str) -> str | None:
    """Run a Telegram command and return the reply, or None when there is nothing to reply."""
    words = text.strip().split()
    # Telegram appends "@BotName" to commands picked from the menu in group chats.
    command = words[0].split("@")[0].lower() if words else ""
    match command:
        case "/pause":
            return controller.pause()
        case "/resume":
            return controller.resume()
        case "/status":
            return controller.status()
        case "/stop":
            # The app sends one "stopped" message for every way of stopping.
            controller.stop("/stop from Telegram")
            return None
        case _:
            return HELP
