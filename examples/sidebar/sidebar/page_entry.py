"""Opt the example's secondary navigation stack into sidebar underlap."""

from functools import wraps

from togax_frost.libs.ios import supports_liquid_glass
from togax_frost.libs.uikit import UIUserInterfaceLayoutDirectionRightToLeft
from togax_frost.page_entry import ios  # noqa: F401 - install standard page hooks
from togax_frost.page_entry.ios.scaffolds.appearance import (
    apply_bleed,
    page_edges_changed,
)
from togax_frost.page_entry.ios.scaffolds.base import bind_page
from togax_frost.page_entry.ios.scaffolds.safe_area import apply_safe_area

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
    bind_page(page)
    page.allow_top_blur = not (page is self.container and self.navigation_bar_hidden)
    safe = page.native.safeAreaInsets
    # The standard hook reserves only the visible sidebar.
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
    page.allow_left_blur = page.relay_left = left
    page.allow_right_blur = page.relay_right = right


TogaSplitScaffoldImpl.measure_page = _measure_page_with_edges


# Only the Frost subclass opts into safe mode and top bleed.
class SplitScaffoldImpl(TogaSplitScaffoldImpl):
    def apply_page_edges(self, page):
        apply_safe_area(
            page,
            self.interface.safe_mode,
            left=(page.left_inset, page.allow_left_blur, page.relay_left),
            right=(page.right_inset, page.allow_right_blur, page.relay_right),
        )
        apply_bleed(self, page)
        if page_edges_changed(page):
            page.last_refreshed_layout = None

    def notify_resize(self, page):
        self.apply_page_edges(page)
        super().notify_resize(page)

    def notify_pushed_resize(self, page):
        self.apply_page_edges(page)
        super().notify_pushed_resize(page)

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

    def __init__(self, content=None, *, safe_mode=True, bleed_top=False):
        self._safe_mode = bool(safe_mode)
        self._bleed_top = bool(bleed_top)
        super().__init__(content)

    @property
    def safe_mode(self):
        return self._safe_mode

    @safe_mode.setter
    def safe_mode(self, value):
        self._safe_mode = bool(value)
        self._impl.layout_pages()

    @property
    def bleed_top(self):
        return self._bleed_top

    @bleed_top.setter
    def bleed_top(self, value):
        self._bleed_top = bool(value)
        self._impl.layout_pages()

    def _create(self):
        return SplitScaffoldImpl(self)
