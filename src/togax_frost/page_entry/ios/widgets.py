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

    @detailcontainer.DetailContainer.container.setter
    def container(self, container):
        # The context is a plain view. Its controller-backed children belong
        # to the enclosing page, just like children of a Box.
        context = self.context_container
        owner = getattr(container, "content_controller", None)
        if owner is None:
            owner = getattr(container, "controller", None)

        # The context may already contain a list before the page is known.
        # Let Toga detach and reattach it using its normal containment hooks.
        changed = getattr(context, "content_controller", None) is not owner
        if changed:
            content = context.content
            context.content = None
            context.content_controller = owner

        detailcontainer.DetailContainer.container.fset(self, container)
        if changed:
            context.content = content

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
        # Toga already subtracts adjustedContentInset from the document size.
        # Keep its origin unchanged and pass only sidebar coverage to children.
        document = self.document_container
        document.allow_left_blur = bool(left and not self.scroll_horizontal)
        document.allow_right_blur = bool(right and not self.scroll_horizontal)
        document.left_is_sidebar = document.allow_left_blur
        document.right_is_sidebar = document.allow_right_blur
        document.left_sidebar_inset = left if document.allow_left_blur else 0
        document.right_sidebar_inset = right if document.allow_right_blur else 0

        self._update_sidebar_insets()

    _extra_left = 0
    _extra_right = 0

    def content_refreshed(self, container):
        # Toga refreshes the document after Auto Layout and when UIKit
        # changes its adjusted insets. Safe areas may be zero before then.
        self._update_sidebar_insets()
        super().content_refreshed(container)

    def _update_sidebar_insets(self):
        document = self.document_container
        if not (
            document.allow_left_blur
            or document.allow_right_blur
            or self._extra_left
            or self._extra_right
        ):
            return

        view = self.native
        safe = view.safeAreaInsets
        raw = view.contentInset
        adjusted = view.adjustedContentInset
        # Preserve the app's contentInset. UIKit's own contribution is
        # adjustedContentInset minus contentInset on each side.
        left = max(
            0, min(safe.left, document.left_sidebar_inset) - (adjusted.left - raw.left)
        )
        right = max(
            0,
            min(safe.right, document.right_sidebar_inset)
            - (adjusted.right - raw.right),
        )
        if (left, right) != (self._extra_left, self._extra_right):
            raw.left += left - self._extra_left
            raw.right += right - self._extra_right
            # The setter can trigger a synchronous document refresh.
            self._extra_left, self._extra_right = left, right
            view.contentInset = raw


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
