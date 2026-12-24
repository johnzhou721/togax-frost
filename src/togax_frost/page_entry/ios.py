"""PageEntry implementations for the iOS scaffold in johnzhou721/toga dev."""

import re
from functools import cache, wraps
from weakref import ref

from rubicon.objc import ObjCClass

from toga.constants import HIDDEN, NONE
from toga_iOS.container import Container
from toga_iOS.libs import NSBundle
from toga_iOS.scaffolds.base import Scaffold
from toga_iOS.widgets import (
    detailcontainer,
    detailedlist,
    mapview,
    scrollcontainer,
    webview,
)

# NSDirectionalRectEdgeTop
_TOP = 1


@cache
def _system_version():
    device = ObjCClass("UIDevice").currentDevice
    return int(str(device.systemVersion).split(".")[0])


@cache
def _liquid_glass():
    if _system_version() < 26:
        return False
    info = NSBundle.mainBundle.objectForInfoDictionaryKey
    if info("UIDesignRequiresCompatibility"):
        return False
    # An app linked against the older SDK still uses the old design on 26.
    sdk = re.search(r"\d+", str(info("DTSDKName") or ""))
    return sdk is None or int(sdk.group()) >= 26


# Class defaults also cover containers created before the first Frost widget.
# Owners opt in per instance. A plain scroll document or tab starts a new layout.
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


# Toga's root layout calls notify_resize after computing the status/bar inset.
# Hook it here because a window may already have bound on_native_layout.
_notify_resize = Scaffold.notify_resize
_pushed_native_layout = Scaffold.pushed_native_layout


@wraps(_notify_resize)
def _root_layout(self, container):
    container.allow_top_blur = not self.navigation_bar_hidden
    return _notify_resize(self, container)


@wraps(_pushed_native_layout)
def _pushed_layout(self, container):
    container.allow_top_blur = True
    return _pushed_native_layout(self, container)


Scaffold.notify_resize = _root_layout
Scaffold.pushed_native_layout = _pushed_layout


class _NavigationEdge:
    _bound_page = None
    scroll_vertical = True
    scroll_horizontal = False

    @property
    def _scroll_view(self):
        return self.native

    def _track(self, page):
        """Ask older UIKit to observe the correct scroller inside a context."""
        previous = self._bound_page() if self._bound_page is not None else None
        if previous is page:
            return
        view = self._scroll_view
        if previous is not None:
            controller = previous.controller
            if controller.contentScrollViewForEdge(_TOP) == view:
                controller.setContentScrollView(None, forEdge=_TOP)
        self._bound_page = None
        if page is not None and view is not None:
            page.controller.setContentScrollView(view, forEdge=_TOP)
            self._bound_page = ref(page)

    def set_window(self, window):
        if window is None:
            self._track(None)
        super().set_window(window)

    def set_hidden(self, hidden):
        super().set_hidden(hidden)
        if hidden:
            self._track(None)
        elif self.container:
            # A visibility change alone doesn't trigger Pack layout.
            self.interface.refresh()

    def _eligible(self):
        # Boxes share a container. Older bars need one unambiguous path
        # through those boxes to the tracked scroll view.
        widget = self.interface
        while widget is not None:
            if widget.style.visibility == HIDDEN or widget.style.display == NONE:
                return False
            if widget._impl is self.container.content:
                return True
            widget = widget.parent
            if not _liquid_glass() and widget and len(widget.children) != 1:
                return False
        return False

    def set_bounds(self, x, y, width, height):
        container = self.container
        top = bottom = left = right = 0
        page = None
        if container and width > 0 and height > 0 and self._eligible():
            if self.scroll_vertical:
                if container.allow_top_blur and y == 0:
                    top = container.top_inset
                    page = container.blur_page or container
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

        if not _liquid_glass() and _system_version() >= 15:
            self._track(page if top and hasattr(page, "controller") else None)

        self._prepare_viewport(top, bottom, left, right, page)
        super().set_bounds(
            x - left, y - top, width + left + right, height + top + bottom
        )
        self._debug_layout(page, (x, y, width, height), top, _liquid_glass())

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


class DetailContainer(_NavigationEdge, detailcontainer.DetailContainer):
    scroll_horizontal = True
    _scroll_view = None

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Expand the native context, then restore its logical Pack rectangle.
        # Only children reaching the same edges may cancel the insets again.
        context = self.context_container
        left_sidebar = bool(left and self.container.left_is_sidebar)
        right_sidebar = bool(right and self.container.right_is_sidebar)
        if (
            context.top_inset == top
            and context.bottom_inset == bottom
            and context.left_inset == left
            and context.right_inset == right
            and context.blur_page is page
            and context.left_is_sidebar == left_sidebar
            and context.right_is_sidebar == right_sidebar
        ):
            return
        context.allow_top_blur = bool(top)
        context.allow_bottom_blur = bool(bottom)
        context.allow_left_blur = bool(left)
        context.allow_right_blur = bool(right)
        context.left_is_sidebar = left_sidebar
        context.right_is_sidebar = right_sidebar
        context.blur_page = page
        context.top_inset, context.bottom_inset = top, bottom
        context.left_inset, context.right_inset = left, right
        self.last_refreshed_size = None
        context.native.setNeedsLayout()


class ScrollContainer(_NavigationEdge, scrollcontainer.ScrollContainer):
    @property
    def scroll_vertical(self):
        return self.interface.vertical

    @property
    def scroll_horizontal(self):
        return self.interface.horizontal

    def _relay_sidebar(self, sidebar):
        return sidebar and self.scroll_vertical and _liquid_glass()

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Toga already subtracts adjustedContentInset from the document size.
        # Keep its origin unchanged and pass only sidebar coverage to children.
        document = self.document_container
        document.allow_left_blur = bool(left and not self.scroll_horizontal)
        document.allow_right_blur = bool(right and not self.scroll_horizontal)
        document.left_is_sidebar = document.allow_left_blur
        document.right_is_sidebar = document.allow_right_blur
        document.left_sidebar_inset = left if document.allow_left_blur else 0
        document.right_sidebar_inset = right if document.allow_right_blur else 0

        # UIKit normally skips adjustment on the non-scrolling axis.
        if document.allow_left_blur or document.allow_right_blur:
            if not hasattr(self, "_original_adjustment"):
                self._original_adjustment = self.native.contentInsetAdjustmentBehavior
                self.native.contentInsetAdjustmentBehavior = 3  # Always
        elif hasattr(self, "_original_adjustment"):
            self.native.contentInsetAdjustmentBehavior = self._original_adjustment
            del self._original_adjustment


class DetailedList(_NavigationEdge, detailedlist.DetailedList):
    pass


class WebView(_NavigationEdge, webview.WebView):
    scroll_horizontal = True

    @property
    def _scroll_view(self):
        return self.native.scrollView


# Legacy navigation bars cannot track MapKit's private scroll view.
if _liquid_glass():

    class MapView(_NavigationEdge, mapview.MapView):
        scroll_horizontal = True

        @property
        def _scroll_view(self):
            # MKMapView handles its safe area itself. Its internal views are private.
            return None

else:
    MapView = mapview.MapView
