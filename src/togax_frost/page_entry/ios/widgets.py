from rubicon.objc import CGRectMake, NSMakeSize

from toga_iOS.widgets import (
    detailcontainer,
    detailedlist,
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
        context.left_is_sidebar = bool(left and self.container.left_is_sidebar)
        context.right_is_sidebar = bool(right and self.container.right_is_sidebar)
        context.scaffold_page = page
        context.top_inset, context.bottom_inset = top, bottom
        context.left_inset, context.right_inset = left, right
        self.last_refreshed_size = None
        context.native.setNeedsLayout()


class ScrollContainer(_NavigationEdge, scrollcontainer.ScrollContainer):
    _sidebar_insets = None

    @property
    def scroll_vertical(self):
        return self.interface.vertical

    @property
    def scroll_horizontal(self):
        return self.interface.horizontal

    def _relay_sidebar(self, sidebar):
        return sidebar and self.scroll_vertical and supports_liquid_glass()

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Horizontal scrollers consume the sidebar instead of passing it on.
        if self.scroll_horizontal:
            left = right = 0

        document = self.document_container
        if left or right:
            self._sidebar_insets = left, right
            document.left_inset, document.right_inset = self._sidebar_insets
        elif self._sidebar_insets is not None:
            # When the sidebar disappears or horizontal scrolling is enabled,
            # restore Toga's convention of deducting both insets on the right.
            # UIKit already offsets the document origin by the left inset.
            self._sidebar_insets = None
            insets = self.native.adjustedContentInset
            document.left_inset = 0
            document.right_inset = insets.left + insets.right
        else:
            return

        document.allow_left_blur = document.left_is_sidebar = bool(left)
        document.allow_right_blur = document.right_is_sidebar = bool(right)

    def content_refreshed(self, container):
        if self._sidebar_insets is None:
            return super().content_refreshed(container)

        # Toga's adjusted-inset callback can overwrite right_inset, even when
        # only the top inset changes. Pack needs the separate sidebar edges.
        if (container.left_inset, container.right_inset) != self._sidebar_insets:
            container.left_inset, container.right_inset = self._sidebar_insets
            self.interface.content.refresh()
            return

        # The document spans the viewport so nested strips can underlap the
        # sidebar. Only UIKit's own insets affect the native scroll range.
        view = self.native
        insets = view.adjustedContentInset
        width = view.bounds.size.width
        height = max(self.interface.content.layout.height, container.height)
        scroll_width = max(0, width - insets.left - insets.right)
        view.contentSize = NSMakeSize(scroll_width, height)
        container.native.frame = CGRectMake(-insets.left, 0, width, height)


class DetailedList(_NavigationEdge, detailedlist.DetailedList):
    pass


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
