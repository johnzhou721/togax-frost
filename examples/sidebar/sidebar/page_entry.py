"""Opt the example's secondary navigation stack into sidebar underlap."""

from functools import wraps

from togax_frost.libs.ios import supports_liquid_glass
from togax_frost.libs.uikit import UIUserInterfaceLayoutDirectionRightToLeft
from togax_frost.page_entry import ios  # noqa: F401 - install standard page hooks
from togax_frost.page_entry.ios.scaffolds.appearance import apply_bleed

from .scaffold import (
    ONE_BESIDE_SECONDARY,
    PRIMARY,
    SplitScaffold as TogaSplitScaffold,
    SplitScaffoldImpl as TogaSplitScaffoldImpl,
)

# UIUserInterfaceSizeClassRegular and UISplitViewControllerLayoutEnvironmentExpanded.
REGULAR = 2
EXPANDED = 1


def sidebar_visible(split, traits):
    # The split layout environment is specific to the child column. A regular
    # size class alone doesn't guarantee a visible sidebar (e.g. multitasking).
    return (
        supports_liquid_glass()
        and split.traitCollection.horizontalSizeClass == REGULAR
        and traits.splitViewControllerLayoutEnvironment == EXPANDED
        and not split.isCollapsed()
        and split.displayMode == ONE_BESIDE_SECONDARY
        and split.isShowingColumn(PRIMARY)
    )


# Standard PageEntry support for every split scaffold, including plain Toga.
_measure_page = TogaSplitScaffoldImpl.measure_page


@wraps(_measure_page)
def _measure_page_with_edges(self, page):
    _measure_page(self, page)
    page.scaffold_page = page
    page.allow_top_blur = not (page is self.container and self.navigation_bar_hidden)
    safe = page.native.safeAreaInsets
    # Only sidebar overlap belongs in Pack. UIKit handles display cutouts.
    split = self.nav_controller
    visible = sidebar_visible(split, page.native.traitCollection)
    rtl = (
        split.view.effectiveUserInterfaceLayoutDirection
        == UIUserInterfaceLayoutDirectionRightToLeft
    )
    page.left_inset = safe.left if visible and not rtl else 0
    page.right_inset = safe.right if visible and rtl else 0
    left = page.left_inset > 0
    right = page.right_inset > 0
    if (page.allow_left_blur, page.allow_right_blur) != (left, right):
        page.last_refreshed_size = None
    page.allow_left_blur = page.left_is_sidebar = left
    page.allow_right_blur = page.right_is_sidebar = right
    return page.width, page.height


TogaSplitScaffoldImpl.measure_page = _measure_page_with_edges


# Opt-in top bleed, layered on the same edge handling as the standard scaffold.
class SplitScaffoldImpl(TogaSplitScaffoldImpl):
    def measure_page(self, page):
        super().measure_page(page)
        return apply_bleed(self, page)

    def push_detail(self, detail):
        page = self.push(
            detail.interface.detail._impl,
            detail.interface.detail_title,
            detail.detail_hidden,
        )
        page.detail_container = detail.interface
        page.native.setNeedsLayout()
        return page


class SplitScaffold(TogaSplitScaffold):
    """Opt into per-page top bleed on the split scaffold."""

    _bleed_top = False

    @property
    def bleed_top(self):
        return self._bleed_top

    @bleed_top.setter
    def bleed_top(self, value):
        self._bleed_top = bool(value)
        self._impl.layout_pages()

    def _create(self):
        return SplitScaffoldImpl(self)
