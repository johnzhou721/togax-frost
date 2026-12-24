"""Shared PageEntry layout for iOS widgets."""

from toga.constants import HIDDEN, NONE
from togax_frost.libs.ios import supports_liquid_glass


class _NavigationEdge:
    _tracked_page = None
    _tracked_edges = frozenset()
    scroll_vertical = True
    scroll_horizontal = False

    @property
    def _scroll_view(self):
        return self.native

    def _stop_tracking(self):
        page = self._tracked_page() if self._tracked_page else None
        if page is not None:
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

    def set_bounds(self, x, y, width, height):
        container = self.container
        top = bottom = left = right = 0
        page = None
        if container and width > 0 and height > 0 and self._eligible():
            if self.scroll_vertical:
                if container.allow_top_blur and y == 0:
                    top = container.top_inset
                if container.allow_bottom_blur and y + height == container.height:
                    bottom = container.bottom_inset
            if (
                container.allow_left_blur
                and x == 0
                and (
                    self.scroll_horizontal
                    or self._relay_sidebar(container.left_is_sidebar)
                )
            ):
                left = container.left_sidebar_inset or container.left_inset
            if (
                container.allow_right_blur
                and x + width == container.width
                and (
                    self.scroll_horizontal
                    or self._relay_sidebar(container.right_is_sidebar)
                )
            ):
                right = container.right_sidebar_inset or container.right_inset

        if top or bottom or left or right:
            page = container.blur_page or container
            container.track_scroll_view(
                self, top=top, bottom=bottom, left=left, right=right
            )
        else:
            self._stop_tracking()

        self._prepare_viewport(top, bottom, left, right, page)
        super().set_bounds(
            x - left, y - top, width + left + right, height + top + bottom
        )
        self._debug_layout(page, (x, y, width, height), top, supports_liquid_glass())

    def _relay_sidebar(self, sidebar):
        return False

    def _prepare_viewport(self, top, bottom, left, right, page):
        pass

    _debug_timer = None

    def _debug_layout(self, page, bounds, inset, modern):
        tag = f"[PageEntry] {type(self).__name__}@{id(self):x}"
        try:
            print(
                f"{tag} layout glass={modern} pack={bounds} appliedTop={inset} "
                f"page={id(page) if page else None} container={id(self.container)}",
                flush=True,
            )
            self._debug_snapshot(tag, "immediate")
            # Wait for Auto Layout and the navigation transition without
            # forcing layout or changing the scroll view's insets.
            if self._debug_timer is not None:
                self._debug_timer.cancel()
            if self.interface.app is not None:
                self._debug_timer = self.interface.app.loop.call_later(
                    0.6, self._debug_snapshot, tag, "settled"
                )
        except (AttributeError, RuntimeError, TypeError, ValueError) as error:
            print(f"{tag} diagnostic error {error!r}", flush=True)

    def _debug_snapshot(self, tag, phase):
        try:
            container = self.container
            if container is None:
                print(f"{tag} {phase} detached", flush=True)
                return
            parent = container.native
            native = self.native
            print(
                f"{tag} {phase} top={container.allow_top_blur} "
                f"bottom={container.allow_bottom_blur} "
                f"left={container.allow_left_blur} right={container.allow_right_blur}",
                flush=True,
            )
            print(
                f"{tag} {phase} parentFrame={parent.frame} "
                f"parentSafe={parent.safeAreaInsets} "
                f"parentTop={self.container.top_inset} clips={parent.clipsToBounds} "
                f"frame={native.frame} safe={native.safeAreaInsets}",
                flush=True,
            )
            view = self._scroll_view
            if view is not None:
                print(
                    f"{tag} {phase} behavior={view.contentInsetAdjustmentBehavior} "
                    f"raw={view.contentInset} adjusted={view.adjustedContentInset} "
                    f"offset={view.contentOffset} size={view.contentSize} "
                    f"logical_y={view.contentOffset.y + view.adjustedContentInset.top}",
                    flush=True,
                )
        except (AttributeError, RuntimeError, TypeError, ValueError) as error:
            print(f"{tag} {phase} diagnostic error {error!r}", flush=True)
