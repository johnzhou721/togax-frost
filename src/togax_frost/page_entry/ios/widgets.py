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

    def show_detail(self):
        scaffold = self.interface.scaffold._impl
        if hasattr(scaffold, "push_detail"):
            self.detail_container = scaffold.push_detail(self)
        else:
            super().show_detail()

    def refresh_detail_bleed(self):
        if self.detail_container is not None:
            self.detail_container.native.setNeedsLayout()

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Expand the native context, then restore its logical Pack rectangle.
        # Only children reaching the same edges may cancel the insets again.
        context = self.context_container
        context.bleed_top = self._bleed_top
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
    _track_bleeding_scroll = True

    @property
    def scroll_vertical(self):
        return self.interface.vertical

    @property
    def scroll_horizontal(self):
        return self.interface.horizontal

    def set_bounds(self, x, y, width, height):
        """make sure bleed_top with legacy scrolling and partial viewport
        is correct"""
        # Only untracked legacy scrollers need protection below the bar.
        container = self.container
        if (
            container
            and container.bleed_top
            and self.scroll_vertical
            and not supports_liquid_glass()
            and not self._eligible()
        ):
            page = container.scaffold_page
            if page is not None:
                overlap = min(height, max(0, page.original_top_inset - y))
                y += overlap
                height -= overlap
        super().set_bounds(x, y, width, height)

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

        # Cancel UIKit's resting offset once, at the first vertical viewport.
        if self._bleed_top and self.scroll_vertical:
            assert not document.allow_top_blur
            document.top_inset = -adjusted.top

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
        if not sides and not ends and container.top_inset >= 0:
            return super().content_refreshed(container)

        view = self.native
        adjusted = view.adjustedContentInset
        width, height = container.width, container.height
        if self.scroll_horizontal:
            width = max(width, self.interface.content.layout.width)
        if self.scroll_vertical:
            height = max(height, self.interface.content.layout.height)

        # Pack includes the negative bleed inset in the available height.
        # UIKit already includes that distance in its scroll range.
        if container.top_inset < 0:
            height = max(0, height + container.top_inset)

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
