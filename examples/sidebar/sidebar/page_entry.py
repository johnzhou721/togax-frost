"""Opt the example's secondary navigation stack into sidebar underlap."""

from togax_frost.libs.ios import supports_liquid_glass
from togax_frost.libs.uikit import UIUserInterfaceLayoutDirectionRightToLeft
from togax_frost.page_entry import ios  # noqa: F401 - install standard page hooks

from .scaffold import ONE_BESIDE_SECONDARY, PRIMARY, SplitView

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


def update_insets(self, page):
    page.scaffold_page = page
    page.allow_top_blur = page is not self.container or not self.navigation_bar_hidden
    safe = page.native.safeAreaInsets
    if page.allow_top_blur:
        frame = self.secondary.navigationBar.frame
        # In a collapsed split UIKit can park the secondary bar offscreen.
        # The page safe area still reflects the visible navigation stack.
        bar_bottom = frame.origin.y + frame.size.height
        page.top_inset = bar_bottom if bar_bottom > 0 else safe.top
    else:
        page.top_inset = 0
        window = self.interface.window
        if window:
            manager = window._impl.native.windowScene.statusBarManager
            height = manager.statusBarFrame.size.height
            if safe.top >= height:
                page.top_inset = height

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


SplitView.update_insets = update_insets
