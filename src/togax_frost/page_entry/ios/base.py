"""Shared PageEntry layout for iOS widgets."""

from toga.constants import HIDDEN, NONE
from togax_frost.libs.ios import supports_liquid_glass


class _NavigationEdge:
    _prev_scaffold_page = None
    _tracked_edges = frozenset()
    scroll_vertical = True
    scroll_horizontal = False
    ignore_edge_permissions = False

    @property
    def _scroll_view(self):
        return self.native

    def _stop_tracking(self):
        page = self._prev_scaffold_page() if self._prev_scaffold_page else None
        if page is not None:
            # With all insets defaulting to zero, track_scroll_view() clears
            # only the edges still bound to this view on the previous page.
            page.track_scroll_view(self)

    def set_window(self, window):
        if window is None:
            self._stop_tracking()
        super().set_window(window)

    def set_hidden(self, hidden):
        super().set_hidden(hidden)
        if hidden:
            self._stop_tracking()
        elif self.container:
            # A visibility change alone doesn't trigger Pack layout.
            self.interface.refresh()

    def _eligible(self):
        widget = self.interface
        if widget.style.visibility == HIDDEN or widget.style.display == NONE:
            return False
        # Decorative backgrounds never compete to drive a legacy bar.
        if (
            self.ignore_edge_permissions or not self.scroll_vertical
        ) and self._scroll_view is None:
            return True
        # Scroll documents only forward safe edges. Their sibling strips
        # never compete to drive a legacy navigation bar.
        if supports_liquid_glass() or self.container.scaffold_page is None:
            return True

        # Older bars need an unambiguous path through single-child boxes.
        while widget._impl is not self.container.content:
            widget = widget.parent
            if widget is None or len(widget.children) != 1:
                return False
            if widget.style.visibility == HIDDEN or widget.style.display == NONE:
                return False
        return True

    _bleed_top = False
    _track_bleeding_scroll = False

    def set_bounds(self, x, y, width, height):
        container = self.container
        top = bottom = left = right = 0
        page = container.scaffold_page if container is not None else None
        # A page may bleed even when this child cannot extend under the bar.
        # Clear a previous grant when the viewport becomes embedded or hidden.
        self._bleed_top = False
        if container and width > 0 and height > 0 and self._eligible():
            self._bleed_top = container.bleed_top and y == 0
            # A background can fill reserved space without moving Pack children.
            force = self.ignore_edge_permissions and self._scroll_view is None
            if y == 0 and (container.allow_top_blur or (force and not self._bleed_top)):
                if self.scroll_vertical or (self._can_relay and container.relay_top):
                    assert not container.bleed_top and container.top_inset >= 0
                    top = container.top_inset
            if y + height + 1 >= container.height and (
                force or container.allow_bottom_blur
            ):
                if self.scroll_vertical or (self._can_relay and container.relay_bottom):
                    bottom = container.bottom_inset
            if (force or container.allow_left_blur) and x == 0:
                if self.scroll_horizontal or (self._can_relay and container.relay_left):
                    left = container.left_inset
            if x + width + 1 >= container.width and (
                force or container.allow_right_blur
            ):
                if self.scroll_horizontal or (
                    self._can_relay and container.relay_right
                ):
                    right = container.right_inset

        # A bleeding scroll view already fills the top edge. Keep UIKit's
        # scroll-edge appearance tracking without extending its frame again.
        track_top = bool(top) or (
            self._track_bleeding_scroll and self._bleed_top and self.scroll_vertical
        )
        if page is not None and (track_top or bottom):
            page.track_scroll_view(self, top=track_top, bottom=bottom)
        else:
            self._stop_tracking()

        self._prepare_viewport(top, bottom, left, right, page)
        super().set_bounds(
            x - left, y - top, width + left + right, height + top + bottom
        )

    _can_relay = False

    def _prepare_viewport(self, top, bottom, left, right, page):
        pass
