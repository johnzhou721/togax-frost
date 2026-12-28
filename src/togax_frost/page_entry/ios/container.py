"""Container metadata and scroll tracking for PageEntry."""

from weakref import ref

from toga_iOS.container import Container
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
# Only the owning page points to itself. Contexts inherit the page reference.
Container.scaffold_page = None
Container.bleed_top = False
Container.top_scrim = None
Container.original_top_inset = 0
Container.allow_top_blur = False
Container.allow_bottom_blur = False
Container.allow_left_blur = False
Container.allow_right_blur = False
Container.relay_left = False
Container.relay_right = False
Container.relay_top = False
Container.relay_bottom = False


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

    controller = self.controller
    edges = set()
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

    previous = widget._prev_scaffold_page() if widget._prev_scaffold_page else None
    old_edges = widget._tracked_edges
    if previous is not None:
        old_controller = previous.controller
        removed = old_edges - edges if previous is self else old_edges
        for edge in removed:
            if old_controller.contentScrollViewForEdge(edge) == view:
                old_controller.setContentScrollView(None, forEdge=edge)

        scrim = previous.top_scrim
        if scrim and scrim.scroll_view == view and NSDirectionalRectEdgeTop in removed:
            scrim.track(None)

    if top and self.top_scrim and widget._track_bleeding_scroll:
        self.top_scrim.track(view)

    added = edges - old_edges if previous is self else edges
    for edge in added:
        controller.setContentScrollView(view, forEdge=edge)
    widget._prev_scaffold_page = ref(self) if edges else None
    widget._tracked_edges = edges


Container.track_scroll_view = track_scroll_view
