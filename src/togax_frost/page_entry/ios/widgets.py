from rubicon.objc import CGRectMake, NSMakeSize

from toga_iOS.widgets import (
    detailcontainer,
    mapview,
    scrollcontainer,
    webview,
)
from togax_frost.libs.ios import supports_liquid_glass

from .base import _NavigationEdge


class DetailContainer(_NavigationEdge, detailcontainer.DetailContainer):
    scroll_horizontal = True
    _scroll_view = None

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Expand the native context, then restore its logical Pack rectangle.
        # Only children reaching the same edges may cancel the insets again.
        context = self.context_container
        context.allow_top_blur = bool(top)
        context.allow_bottom_blur = bool(bottom)
        context.allow_left_blur = bool(left)
        context.allow_right_blur = bool(right)
        context.relay_left = bool(left and self.container.relay_left)
        context.relay_right = bool(right and self.container.relay_right)
        context.relay_top = bool(top and self.container.relay_top)
        context.relay_bottom = bool(bottom and self.container.relay_bottom)
        context.scaffold_page = page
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

    _can_relay = True

    def _prepare_viewport(self, top, bottom, left, right, page):
        # UIKit consumes the scrolling axes. Only the other axes can pass
        # their safe edges through to a nested viewport.
        if self.scroll_horizontal:
            left = right = 0
        if self.scroll_vertical:
            top = bottom = 0

        document = self.document_container
        document.allow_left_blur = document.relay_left = bool(left)
        document.allow_right_blur = document.relay_right = bool(right)
        document.allow_top_blur = document.relay_top = bool(top)
        document.allow_bottom_blur = document.relay_bottom = bool(bottom)
        self._set_document_insets(top, bottom, left, right)

    def _set_document_insets(self, top, bottom, left, right):
        document = self.document_container
        adjusted = self.native.adjustedContentInset
        # On consumed axes UIKit shifts the origin, so deduct both ends
        # from the available size without moving the document again.
        document.left_inset = left
        document.right_inset = (
            right if left or right else adjusted.left + adjusted.right
        )
        document.top_inset = top
        document.bottom_inset = (
            bottom if top or bottom else adjusted.top + adjusted.bottom
        )

    def update_insets(self):
        document = self.document_container
        parent = self.container
        self._set_document_insets(
            parent.top_inset if parent and document.relay_top else 0,
            parent.bottom_inset if parent and document.relay_bottom else 0,
            parent.left_inset if parent and document.relay_left else 0,
            parent.right_inset if parent and document.relay_right else 0,
        )
        self.native.refreshContent()

    def content_refreshed(self, container):
        sides = container.relay_left or container.relay_right
        ends = container.relay_top or container.relay_bottom
        if not sides and not ends:
            return super().content_refreshed(container)

        view = self.native
        adjusted = view.adjustedContentInset
        width, height = container.width, container.height
        if self.scroll_horizontal:
            width = max(width, self.interface.content.layout.width)
        if self.scroll_vertical:
            height = max(height, self.interface.content.layout.height)

        # Span the viewport on relayed axes without adding scroll travel.
        bounds = view.bounds.size
        if sides:
            width = max(0, bounds.width - adjusted.left - adjusted.right)
        if ends:
            height = max(0, bounds.height - adjusted.top - adjusted.bottom)
        view.contentSize = NSMakeSize(width, height)
        # UIKit may synchronously adjust the insets during a resize.
        adjusted = view.adjustedContentInset
        container.native.frame = CGRectMake(
            -adjusted.left if sides else 0,
            -adjusted.top if ends else 0,
            bounds.width if sides else width,
            bounds.height if ends else height,
        )


class WebView(_NavigationEdge, webview.WebView):
    scroll_horizontal = True

    @property
    def _scroll_view(self):
        return self.native.scrollView


# Legacy navigation bars cannot track MapKit's private scroll view.
if supports_liquid_glass():

    class MapView(_NavigationEdge, mapview.MapView):
        scroll_horizontal = True

        @property
        def _scroll_view(self):
            # MKMapView handles its safe area itself. Its internal views are private.
            return None

else:
    MapView = mapview.MapView
