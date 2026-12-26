"""Opt the example's secondary navigation stack into sidebar underlap."""

from functools import wraps

from togax_frost.libs.ios import supports_liquid_glass
from togax_frost.libs.uikit import UIUserInterfaceLayoutDirectionRightToLeft
from togax_frost.page_entry import ios  # noqa: F401 - install standard page hooks

from .scaffold import ONE_BESIDE_SECONDARY, PRIMARY, ContentNavigation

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


_update_insets = ContentNavigation.update_insets


@wraps(_update_insets)
def update_insets(self, page):
    _update_insets(self, page)
    # The standard PageEntry scaffold hooks supply scaffold_page and top blur.
    # Only the covered part of the secondary view belongs under the sidebar.
    visible = sidebar_visible(self.split, page.native.traitCollection)
    if not visible:
        # UIKit handles display cutouts via the scroll view's adjusted insets.
        page.left_inset = page.right_inset = 0
    rtl = (
        self.split.view.effectiveUserInterfaceLayoutDirection
        == UIUserInterfaceLayoutDirectionRightToLeft
    )
    left = visible and not rtl and page.left_inset > 0
    right = visible and rtl and page.right_inset > 0
    if (page.allow_left_blur, page.allow_right_blur) != (left, right):
        # Invalidate Toga's size cache even if only the permission changed.
        if page is self.container:
            self.last_refreshed_size = None
        else:
            page.last_refreshed_size = None
    page.allow_left_blur = page.left_is_sidebar = left
    page.allow_right_blur = page.right_is_sidebar = right


ContentNavigation.update_insets = update_insets
