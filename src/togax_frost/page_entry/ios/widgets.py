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

UIUserInterfaceIdiomPhone = 0
UIScrollViewContentInsetAdjustmentAlways = 3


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
    @property
    def scroll_vertical(self):
        return self.interface.vertical

    @property
    def scroll_horizontal(self):
        return self.interface.horizontal

    def _relay_sidebar(self, sidebar):
        return sidebar and self.scroll_vertical and supports_liquid_glass()

    def _prepare_viewport(self, top, bottom, left, right, page):
        document = self.document_container
        # Only a vertical viewport passes sidebar coverage through its document.
        # Horizontal scrollers use UIKit's own adjusted insets.
        if self.scroll_horizontal:
            left = right = 0
        if left or right:
            document.left_inset, document.right_inset = left, right
        elif document.left_is_sidebar or document.right_is_sidebar:
            insets = self.native.adjustedContentInset
            document.left_inset = 0
            document.right_inset = insets.left + insets.right

        document.allow_left_blur = document.left_is_sidebar = bool(left)
        document.allow_right_blur = document.right_is_sidebar = bool(right)
        self._sidebar_insets = left, right

    _sidebar_insets = (0, 0)
    _previous_adjustment = None

    def _adjust_phone_insets(self):
        # A landscape cutout is part of the viewport, not a navigation edge.
        # Ask UIKit to inset even when the content currently fits the width.
        view = self.native
        safe = view.safeAreaInsets
        if (
            self.scroll_horizontal
            and view.traitCollection.userInterfaceIdiom == UIUserInterfaceIdiomPhone
            and (safe.left or safe.right)
        ):
            if self._previous_adjustment is None:
                self._previous_adjustment = view.contentInsetAdjustmentBehavior
                view.contentInsetAdjustmentBehavior = (
                    UIScrollViewContentInsetAdjustmentAlways
                )
        elif self._previous_adjustment is not None:
            original = self._previous_adjustment
            self._previous_adjustment = None
            view.contentInsetAdjustmentBehavior = original

    def content_refreshed(self, container):
        self._adjust_phone_insets()
        left, right = self._sidebar_insets
        if not (left or right):
            return super().content_refreshed(container)

        # Toga's adjusted-inset delegate combines both sides into right_inset.
        # Restore the split before laying out the document's children again.
        if (container.left_inset, container.right_inset) != (left, right):
            container.left_inset, container.right_inset = left, right
            self.interface.content.refresh()
            return

        # Cover the entire viewport so UIKit can propagate the sidebar safe
        # area through the document. Keep the scroll range limited to the
        # usable width, even if UIKit already inset the outer scroll view.
        view = self.native
        insets = view.adjustedContentInset
        width = view.bounds.size.width
        height = max(self.interface.content.layout.height, container.height)
        view.contentSize = NSMakeSize(
            max(0, width - insets.left - insets.right), height
        )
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
