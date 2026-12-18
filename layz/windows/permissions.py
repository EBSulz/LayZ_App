"""Windows asks for no permission to move the mouse, click or hear ESC."""

PERMISSIONS: tuple[str, ...] = ()


def granted_permissions() -> dict[str, bool]:
    return {}


def ask_for_permission(permission: str) -> None:
    raise ValueError(f"Unknown permission: {permission}")
