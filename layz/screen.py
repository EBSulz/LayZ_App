from Quartz import CGSessionCopyCurrentDictionary


def is_screen_locked() -> bool:
    session = CGSessionCopyCurrentDictionary()
    return bool(session and session.get("CGSSessionScreenIsLocked", False))
