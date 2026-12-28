"""Combine measured page edges with UIKit's safe area."""

EDGES = ("top", "bottom", "left", "right")


def restore_edges(page):
    """Undo only the safe-area overlay before the next native measurement.

    Toga remeasures the top on every pass, but can leave other edges untouched.
    A previous safe inset must not become a permanent minimum after rotation.
    """
    for name, value in getattr(page, "_before_safe_area", {}).items():
        setattr(page, name, value)
    page._before_safe_area = {}


def apply_safe_area(page):
    """Preserve each occupied edge's blur and relay permissions."""
    safe = page.native.safeAreaInsets
    original = {}
    for edge in EDGES:
        inset = f"{edge}_inset"
        current = getattr(page, inset)
        minimum = getattr(safe, edge)
        if minimum <= current:
            continue

        original[inset] = current
        setattr(page, inset, minimum)
        if current == 0:
            # Only a newly reserved edge can grant new extension rights.
            for flag in (f"allow_{edge}_blur", f"relay_{edge}"):
                original[flag] = getattr(page, flag)
                setattr(page, flag, True)
    page._before_safe_area = original
