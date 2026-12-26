from rubicon.objc import CGRectMake, NSMakeSize, objc_method, objc_property, send_super

from toga_iOS.libs import UIView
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
    @property
    def scroll_vertical(self):
        return self.interface.vertical

    @property
    def scroll_horizontal(self):
        return self.interface.horizontal

    def _relay_sidebar(self, sidebar):
        return sidebar and not self.scroll_horizontal and supports_liquid_glass()

    def _prepare_viewport(self, top, bottom, left, right, page):
        # Horizontal scrollers consume the sidebar instead of passing it on.
        if self.scroll_horizontal:
            left = right = 0

        document = self.document_container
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

    def update_insets(self):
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
            return super().content_refreshed(container)

        # The document spans the viewport so nested strips can underlap the
        # sidebar. Only UIKit's own insets affect the native scroll range.
        view = self.native
        insets = view.adjustedContentInset
        width = view.bounds.size.width
        height = container.height
        if self.scroll_vertical:
            height = max(self.interface.content.layout.height, height)
        scroll_width = max(0, width - insets.left - insets.right)
        view.contentSize = NSMakeSize(scroll_width, height)
        container.native.frame = CGRectMake(-insets.left, 0, width, height)


class FrostListBackground(UIView):
    impl = objc_property(object, weak=True)

    @objc_method
    def safeAreaInsetsDidChange(self) -> None:
        send_super(__class__, self, "safeAreaInsetsDidChange")
        # An exposed row action can stay pinned to the old safe area.
        impl = self.impl
        if impl is not None and impl.native.isEditing():
            impl.native.setEditing(False, animated=False)


class DetailedList(_NavigationEdge, detailedlist.DetailedList):
    # Let row swipe actions extend under the sidebar.
    scroll_horizontal = True

    def create(self):
        super().create()
        # UIKit keeps the background fixed to the table's bounds while rows
        # scroll, so it receives inset changes even without a Pack layout.
        background = FrostListBackground.alloc().init()
        background.impl = self
        background.userInteractionEnabled = False
        self.native.backgroundView = background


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
