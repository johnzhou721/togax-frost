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
        context.left_is_sidebar = bool(left and self.container.left_is_sidebar)
        context.right_is_sidebar = bool(right and self.container.right_is_sidebar)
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
        # Legacy embedded scrollers start below the bar. Move only their
        # top edge so the last row stays above any controls below the view.
        container = self.container
        if container and container.bleed_top and self.scroll_vertical:
            page = container.scaffold_page
            if (
                page
                and page.top_scrim
                and not self._fills_page(page, x, y, width, height)
            ):
                bottom = y + height
                y = min(bottom, max(y, page.original_top_inset))
                height = bottom - y
        super().set_bounds(x, y, width, height)

    def _fills_page(self, page, x, y, width, height):
        # Only the single-child path covering the page can drive the scrim.
        return (
            x == 0
            and y == 0
            and width + 1 >= page.width
            and height + 1 >= page.height
            and self._eligible()
        )

    def _relay_sidebar(self, sidebar):
        return sidebar and not self.scroll_horizontal and supports_liquid_glass()

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Horizontal scrollers consume the sidebar instead of passing it on.
        if self.scroll_horizontal:
            left = right = 0

        document = self.document_container
        self._update_document_top()
        was_relaying = document.left_is_sidebar or document.right_is_sidebar
        document.allow_left_blur = document.left_is_sidebar = bool(left)
        document.allow_right_blur = document.right_is_sidebar = bool(right)
        if left or right:
            document.left_inset, document.right_inset = left, right
        elif was_relaying:
            # The sidebar disappeared or horizontal scrolling was enabled.
            # Clear the layout offset before restoring Toga's width deduction.
            document.left_inset = 0
            super().update_insets()

    def _update_document_top(self):
        """if there's a bleed top then apply it to the document
        is all what this is saying"""
        # UIKit still shifts the resting offset by the adjusted top. Cancel
        # that shift in Pack only, once, at the first vertical viewport.
        document = self.document_container
        if self._bleed_top and self.scroll_vertical:
            assert not document.allow_top_blur
            document.top_inset = -self.native.adjustedContentInset.top
        elif document.top_inset < 0:
            # Remove only Frost's previous compensation. Leave normal
            # document insets and UIKit's automatic adjustment alone.
            document.top_inset = 0

    def update_insets(self):
        self._update_document_top()
        document = self.document_container
        if not (document.left_is_sidebar or document.right_is_sidebar):
            return super().update_insets()

        # A document can move between containers. Read the current sidebar
        # widths and clear any inset left over from the previous layout.
        parent = self.container
        document.left_inset = (
            parent.left_inset
            if parent and parent.left_is_sidebar and document.left_is_sidebar
            else 0
        )
        document.right_inset = (
            parent.right_inset
            if parent and parent.right_is_sidebar and document.right_is_sidebar
            else 0
        )
        insets = self.native.adjustedContentInset
        document.bottom_inset = insets.top + insets.bottom
        self.native.refreshContent()

    def content_refreshed(self, container):
        if not (container.left_is_sidebar or container.right_is_sidebar):
            if not container.top_inset:
                return super().content_refreshed(container)

            # The negative layout inset increases Pack height. UIKit already
            # includes that distance in the scroll range, so omit it here.
            width = container.width
            if self.scroll_horizontal:
                width = max(width, self.interface.content.layout.width)
            height = max(container.height, self.interface.content.layout.height)
            height = max(0, height + container.top_inset)
            self.native.contentSize = NSMakeSize(width, height)
            container.native.frame = CGRectMake(0, 0, width, height)
            return

        # The document spans the viewport so nested strips can underlap the
        # sidebar. Only UIKit's own insets affect the native scroll range.
        view = self.native
        insets = view.adjustedContentInset
        width = view.bounds.size.width
        height = container.height
        if self.scroll_vertical:
            height = max(self.interface.content.layout.height, height)
        scroll_width = max(0, width - insets.left - insets.right)
        height = max(0, height + container.top_inset)
        view.contentSize = NSMakeSize(scroll_width, height)
        # Setting contentSize can change the adjusted inset synchronously
        # when the view briefly becomes horizontally scrollable during resize.
        container.native.frame = CGRectMake(
            -view.adjustedContentInset.left, 0, width, height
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
