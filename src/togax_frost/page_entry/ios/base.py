"""Shared PageEntry layout for iOS widgets."""

from toga.constants import HIDDEN, NONE
from togax_frost.libs.ios import supports_liquid_glass


class _NavigationEdge:
    _prev_scaffold_page = None
    _tracked_edges = frozenset()
    scroll_vertical = True
    scroll_horizontal = False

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
        if supports_liquid_glass():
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
            if self.scroll_vertical:
                if container.allow_top_blur and y == 0:
                    assert not container.bleed_top and container.top_inset >= 0
                    top = container.top_inset
                if container.allow_bottom_blur and y + height + 1 >= container.height:
                    bottom = container.bottom_inset
            if (
                container.allow_left_blur
                and x == 0
                and (
                    self.scroll_horizontal
                    or self._relay_sidebar(container.left_is_sidebar)
                )
            ):
                left = container.left_inset
            if (
                container.allow_right_blur
                and x + width + 1 >= container.width
                and (
                    self.scroll_horizontal
                    or self._relay_sidebar(container.right_is_sidebar)
                )
            ):
                right = container.right_inset

        elif (
            self._track_bleeding_scroll
            and self.scroll_vertical
            and page is not None
            and container.bleed_top
            and not supports_liquid_glass()
        ):
            # On legacy iOS an embedded scroller cannot drive the bar's
            # material. A content inset would scroll away with the first row.
            # Clip the viewport to the bar's bottom, keeping its lower edge
            # fixed so the last row and any controls below it stay reachable.
            overlap = min(height, max(0, page.original_top_inset - y))
            y += overlap
            height -= overlap

        # A bleeding scroll view already fills the top edge. Keep UIKit's
        # scroll-edge appearance tracking without extending its frame again.
        track_top = bool(top) or (
            self._track_bleeding_scroll and self._bleed_top and self.scroll_vertical
        )
        if page is not None and (track_top or bottom or left or right):
            page.track_scroll_view(
                self, top=track_top, bottom=bottom, left=left, right=right
            )
        else:
            self._stop_tracking()

        self._prepare_viewport(top, bottom, left, right, page)
        super().set_bounds(
            x - left, y - top, width + left + right, height + top + bottom
        )

    def _relay_sidebar(self, sidebar):
        return False

    def _prepare_viewport(self, top, bottom, left, right, page):
        pass
