"""Container metadata and scaffold layout hooks for PageEntry."""

from functools import wraps
from weakref import ref

from toga_iOS.container import Container
from toga_iOS.scaffolds import base as scaffold
from togax_frost.libs.ios import supports_liquid_glass, system_version
from togax_frost.libs.uikit import (
    NSDirectionalRectEdgeBottom,
    NSDirectionalRectEdgeLeading,
    NSDirectionalRectEdgeTop,
    NSDirectionalRectEdgeTrailing,
    UIUserInterfaceLayoutDirectionRightToLeft,
)

# Class defaults also cover containers created before the first Frost widget.
# Owners opt in per instance. A plain scroll document or tab starts a new layout.
Container.scaffold_tracked = False
Container.allow_top_blur = False
Container.allow_bottom_blur = False
Container.allow_left_blur = False
Container.allow_right_blur = False
Container.left_is_sidebar = False
Container.right_is_sidebar = False
Container.blur_page = None
# A scroll document stores both horizontal adjustments in right_inset.
# Keep its actual sidebar coverage separate from those layout deductions.
Container.left_sidebar_inset = 0
Container.right_sidebar_inset = 0


class _ScaffoldContainer(scaffold.ControlledContainer):
    # Both the root and each pushed page own their own tracking controller.
    scaffold_tracked = True


# Only change the constructor used by scaffolds. Other controlled containers
# (e.g. OptionContainer tabs) do not automatically own a navigation page.
scaffold.ControlledContainer = _ScaffoldContainer


# Toga's root layout calls notify_resize after computing the status/bar inset.
# Hook it here because a window may already have bound on_native_layout.
_notify_resize = scaffold.Scaffold.notify_resize
_pushed_native_layout = scaffold.Scaffold.pushed_native_layout


@wraps(_notify_resize)
def _root_layout(self, container):
    # The root can predate the first PageEntry widget.
    container.scaffold_tracked = True
    container.allow_top_blur = not self.navigation_bar_hidden
    return _notify_resize(self, container)


@wraps(_pushed_native_layout)
def _pushed_layout(self, container):
    container.allow_top_blur = True
    return _pushed_native_layout(self, container)


scaffold.Scaffold.notify_resize = _root_layout
scaffold.Scaffold.pushed_native_layout = _pushed_layout


def track_scroll_view(self, widget, *, top=0, bottom=0, left=0, right=0):
    """Bind the scroll view to each covered edge of its owning controller.

    Call without insets to release the widget's previous bindings. A different
    scroll view may already have taken over during a navigation transition.
    """
    if supports_liquid_glass() or system_version() < 15:
        return
    view = widget._scroll_view
    if view is None:
        return

    page = self.blur_page or self
    controller = page.controller if page.scaffold_tracked else None
    edges = set()
    if controller is not None:
        if top:
            edges.add(NSDirectionalRectEdgeTop)
        if bottom:
            edges.add(NSDirectionalRectEdgeBottom)
        if left or right:
            rtl = (
                controller.view.effectiveUserInterfaceLayoutDirection
                == UIUserInterfaceLayoutDirectionRightToLeft
            )
            leading, trailing = (right, left) if rtl else (left, right)
            if leading:
                edges.add(NSDirectionalRectEdgeLeading)
            if trailing:
                edges.add(NSDirectionalRectEdgeTrailing)

    previous = widget._tracked_page() if widget._tracked_page else None
    old_edges = widget._tracked_edges
    if previous is not None:
        old_controller = previous.controller
        removed = old_edges - edges if previous is page else old_edges
        for edge in removed:
            if old_controller.contentScrollViewForEdge(edge) == view:
                old_controller.setContentScrollView(None, forEdge=edge)

    added = edges - old_edges if previous is page else edges
    for edge in added:
        controller.setContentScrollView(view, forEdge=edge)
    widget._tracked_page = ref(page) if edges else None
    widget._tracked_edges = edges


Container.track_scroll_view = track_scroll_view
