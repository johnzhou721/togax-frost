"""Combine freshly measured page edges with UIKit's safe area."""


def safe_edge(minimum, inset, allow_blur=False, relay=False):
    """Only a previously unoccupied edge gains new extension permissions."""
    if inset == 0 and minimum > 0:
        return minimum, True, True
    return max(inset, minimum), allow_blur, relay


def apply_safe_area(page, enabled, *, left=(0, False, False), right=(0, False, False)):
    """Toga measures the top. Only the split scaffold reserves side space."""
    safe = page.native.safeAreaInsets if enabled else None
    page.top_inset, page.allow_top_blur, page.relay_top = safe_edge(
        safe.top if enabled else 0, page.top_inset, page.allow_top_blur
    )
    page.bottom_inset, page.allow_bottom_blur, page.relay_bottom = safe_edge(
        safe.bottom if enabled else 0, 0
    )
    page.left_inset, page.allow_left_blur, page.relay_left = safe_edge(
        safe.left if enabled else 0, *left
    )
    page.right_inset, page.allow_right_blur, page.relay_right = safe_edge(
        safe.right if enabled else 0, *right
    )
