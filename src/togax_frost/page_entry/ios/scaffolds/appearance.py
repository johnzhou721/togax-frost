"""Resolve the page's top inset before caching its layout size."""

from togax_frost.libs.ios import supports_liquid_glass

from ..scrim import NavigationScrim


def apply_bleed(scaffold, page):
    """Apply the page's bleed policy and return its layout cache key."""
    hidden_root = page is scaffold.container and scaffold.navigation_bar_hidden
    legacy = not supports_liquid_glass()
    detail = getattr(page, "detail_container", None)
    bleed = detail.detail_bleed_top if detail is not None else None
    if bleed is None:
        bleed = scaffold.interface.bleed_top

    page.scaffold_page = page
    page.original_top_inset = page.top_inset
    page.bleed_top = bool(bleed and not (legacy and hidden_root))
    page.allow_top_blur = not hidden_root and not page.bleed_top
    if page.bleed_top:
        page.top_inset = 0

    if legacy:
        _layout_scrim(page)

    if page.bleed_top:
        return page.width, page.height, page.original_top_inset
    return page.width, page.height


def _layout_scrim(page):
    # Remove an outdated scrim if no longer bleeding.
    if not page.bleed_top or page.original_top_inset <= 0:
        if page.top_scrim is not None:
            page.top_scrim.remove()
            page.top_scrim = None
        return

    # Static and embedded layouts keep the full gradient behind the bar.
    if page.top_scrim is None:
        page.top_scrim = NavigationScrim(page)
    page.top_scrim.resize(page.native.bounds.size.width, page.original_top_inset)
