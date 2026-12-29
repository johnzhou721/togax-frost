"""Resolve the page's top inset and navigation appearance."""

from togax_frost.libs.ios import supports_liquid_glass
from togax_frost.libs.uikit import UIDevice, UIUserInterfaceIdiomPad

from ..scrim import NavigationScrim


def _below_status_bar(scaffold, page):
    """An iPad window can sit entirely below the system status bar."""
    if UIDevice.currentDevice.userInterfaceIdiom != UIUserInterfaceIdiomPad:
        return False
    window = scaffold.interface.window
    scene = window._impl.native.windowScene if window else None
    manager = scene.statusBarManager if scene else None
    # Toga has already reduced the layout inset to zero or the bar height.
    # Compare the actual safe area, including any rounded window corners.
    return bool(
        manager and page.native.safeAreaInsets.top < manager.statusBarFrame.size.height
    )


def page_edges(page):
    """Snapshot the resolved edges that affect the content layout.

    The pre-bleed height can change while the final top inset stays zero.
    The scrim and embedded legacy scrollers still need that height.
    """
    return (
        page.top_inset,
        page.original_top_inset,
        page.bottom_inset,
        page.left_inset,
        page.right_inset,
        page.bleed_top,
        page.allow_top_blur,
        page.relay_top,
    )


def page_edges_changed(page):
    # Native layout has already overwritten top_inset. Compare completed
    # layouts so a steady bleeding page doesn't refresh on every callback.
    edges = page_edges(page)
    if edges == getattr(page, "_last_page_edges", None):
        return False
    page._last_page_edges = edges
    return True


def apply_bleed(scaffold, page):
    """Apply explicit top bleed after safe-area adjustment."""
    hidden_root = page is scaffold.container and scaffold.navigation_bar_hidden
    legacy = not supports_liquid_glass()
    detail = getattr(page, "detail_container", None)
    bleed = detail.detail_bleed_top if detail is not None else None
    if bleed is None:
        bleed = scaffold.interface.bleed_top

    assert page.scaffold_page is page
    page.original_top_inset = page.top_inset
    if hidden_root and bleed:
        bleed = not legacy and _below_status_bar(scaffold, page)
    page.bleed_top = bool(bleed)
    if page.bleed_top:
        page.allow_top_blur = page.relay_top = False
        page.top_inset = 0

    if legacy:
        _layout_scrim(page)


def _layout_scrim(page):
    # Remove an outdated scrim if no longer bleeding.
    if not page.bleed_top or page.original_top_inset <= 0:
        if page.top_scrim is not None:
            page.top_scrim.remove()
            page.top_scrim = None
        return

    # The gradient starts fully visible until a tracked scroller moves.
    if page.top_scrim is None:
        page.top_scrim = NavigationScrim(page)
    page.top_scrim.resize(page.native.bounds.size.width, page.original_top_inset)
