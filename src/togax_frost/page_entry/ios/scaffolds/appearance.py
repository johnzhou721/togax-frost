"""Resolve the page's top inset before caching its layout size."""

from togax_frost.libs.ios import supports_liquid_glass

from ..scrim import NavigationScrim


def apply_bleed(page, default, *, hidden_root=False):
    """Resolve a pushed page's override or inherit the scaffold default."""
    detail = getattr(page, "detail_container", None)
    override = detail.detail_bleed_top if detail is not None else None
    requested = default if override is None else override
    legacy = not supports_liquid_glass()
    enabled = bool(requested and not (legacy and hidden_root))
    changed = page.bleed_top != enabled or page.original_top_inset != page.top_inset
    page.bleed_top = enabled
    page.original_top_inset = page.top_inset
    if enabled:
        page.top_inset = 0
        page.allow_top_blur = False

    if legacy:
        _layout_scrim(page)
    return changed


def _layout_scrim(page):
    # Remove an outdated scrim if no longer bleeding.
    if not page.bleed_top or page.original_top_inset <= 0:
        if page.top_scrim is not None:
            page.top_scrim.remove()
            page.top_scrim = None
        return

    # Create a new scrim, and resize it appropriatealy.
    if page.top_scrim is None:
        page.top_scrim = NavigationScrim(page)
    height = page.native.safeAreaInsets.top or page.original_top_inset
    page.top_scrim.resize(page.native.bounds.size.width, height)
