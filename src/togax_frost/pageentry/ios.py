"""PageEntry implementations for the iOS scaffold in johnzhou721/toga dev."""

import re
from functools import cache
from weakref import ref

from rubicon.objc import ObjCClass
from toga_iOS.libs import NSBundle
from toga_iOS.widgets import (
    detailcontainer,
    detailedlist,
    mapview,
    scrollcontainer,
    webview,
)

from ._navigation import edge_widgets, top_page

# NSDirectionalRectEdgeTop
_TOP = 1
# UIScrollViewContentInsetAdjustmentAlways
_ALWAYS = 3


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


class _NavigationEdge:
    _bound_page = None
    uses_top_edge = True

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

    def set_bounds(self, x, y, width, height):
        # Toga has already applied margins and ancestor offsets. Work only
        # with the native constraints, leaving Pack and the bottom edge alone.
        modern = _liquid_glass()
        page = None
        if y == 0 and height > 0 and width > 0:
            page = top_page(self, simple=not modern)
        inset = max(0, page.top_inset) if page is not None else 0

        # Before iOS 15 the controller only has automatic discovery. On
        # modern iOS, allow UIKit to handle multiple adjacent edge effects.
        if not modern and _system_version() >= 15:
            self._track(page if inset else None)

        self._prepare_viewport(inset)
        super().set_bounds(x, y - inset, width, height + inset)

        self._debug_layout(page, (x, y, width, height), inset, modern)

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
            if self.container is None or self.interface.scaffold is None:
                print(f"{tag} {phase} detached", flush=True)
                return
            host = self.interface.scaffold._impl
            page = top_page(self, simple=not _liquid_glass())
            parent = self.container.native
            native = self.native
            print(
                f"{tag} {phase} matched={id(page) if page else None} "
                f"root={id(host.container)} current={id(host.current_container)} "
                f"rootTop={host.container.top_inset} currentTop={host.current_container.top_inset} "
                f"bar={host.nav_controller.navigationBar.frame} "
                f"rootBarHidden={host.navigation_bar_hidden}",
                flush=True,
            )
            print(
                f"{tag} {phase} parentFrame={parent.frame} parentSafe={parent.safeAreaInsets} "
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
                    f"logicalY={view.contentOffset.y + view.adjustedContentInset.top}",
                    flush=True,
                )
        except (AttributeError, RuntimeError, TypeError, ValueError) as error:
            print(f"{tag} {phase} diagnostic error {error!r}", flush=True)

    def _prepare_viewport(self, inset):
        pass


class DetailContainer(_NavigationEdge, detailcontainer.DetailContainer):
    passes_context_inset = True

    @property
    def _scroll_view(self):
        # Only the scrolling child should register with the controller.
        return None

    def _prepare_viewport(self, inset):
        context = self.context_container
        if context.top_inset != inset:
            # The native context now covers the bar. Its logical height is
            # still bounds.height - top_inset. Constraints add top_inset to
            # every child, so only children extending upward cancel it out.
            # Assign rather than accumulate, even for nested contexts.
            context.top_inset = inset
            # The logical size can be unchanged across an inset change.
            self.last_refreshed_size = None
            context.native.setNeedsLayout()


class ScrollContainer(_NavigationEdge, scrollcontainer.ScrollContainer):
    _has_columns = False

    @property
    def passes_top_edge(self):
        return (
            _liquid_glass()
            and self.interface.horizontal
            and not self.interface.vertical
        )

    @property
    def uses_top_edge(self):
        return self.interface.vertical

    def set_content(self, widget):
        super().set_content(widget)
        if widget is None and self._has_columns:
            # Clearing the document does not trigger content_refreshed.
            self._has_columns = False
            self.interface.refresh()

    def content_refreshed(self, container):
        super().content_refreshed(container)
        # The viewport can be laid out before its document, and replacing
        # the document only refreshes its own layout. Revisit the outer
        # constraints when the document gains or loses an edge scroller.
        if self.passes_top_edge:
            needed = any(edge_widgets(container.content, simple=False))
            if needed != self._has_columns:
                self._has_columns = needed
                self.interface.refresh()

    def _prepare_viewport(self, inset):
        # A horizontal-only host clips its document. Give it room above
        # the document, too. UIKit's default scrollable-axes policy would
        # omit the top inset on this non-scrolling axis. Toga dev subtracts
        # adjustedContentInset when sizing the document and computing offsets.
        if inset and self.passes_top_edge:
            if not hasattr(self, "_original_adjustment"):
                self._original_adjustment = self.native.contentInsetAdjustmentBehavior
                self.native.contentInsetAdjustmentBehavior = _ALWAYS
        elif hasattr(self, "_original_adjustment"):
            self.native.contentInsetAdjustmentBehavior = self._original_adjustment
            del self._original_adjustment


class DetailedList(_NavigationEdge, detailedlist.DetailedList):
    pass


class WebView(_NavigationEdge, webview.WebView):
    @property
    def _scroll_view(self):
        return self.native.scrollView


class MapView(_NavigationEdge, mapview.MapView):
    @property
    def _scroll_view(self):
        # MKMapView handles its safe area itself. Its internal views are private.
        return None
