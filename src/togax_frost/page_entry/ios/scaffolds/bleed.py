"""Top bleed for the standard iOS navigation stack."""

from toga_iOS.scaffolds.base import Scaffold as TogaScaffold

from .appearance import apply_bleed, page_edges
from .base import bind_page, toga_notify_resize
from .safe_area import apply_safe_area


class Scaffold(TogaScaffold):
    _last_root_edges = None

    def refresh_layout(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def notify_resize(self, container):
        bind_page(container)
        container.allow_top_blur = not self.navigation_bar_hidden
        apply_safe_area(container, self.interface.safe_mode)
        apply_bleed(self, container)

        # Toga has already overwritten top_inset before calling notify_resize.
        # Compare completed layouts, then let Toga dispatch the resize once.
        edges = page_edges(container)
        if edges != self._last_root_edges:
            self._last_root_edges = edges
            self.last_refreshed_size = None
        toga_notify_resize(self, container)

    def push_detail(self, detail):
        page = super().push(
            detail.interface.detail._impl,
            title=detail.interface.detail_title,
            on_pop=detail.detail_hidden,
        )
        page.detail_container = detail.interface
        # UIKit may have laid out the page before push returned.
        page.native.setNeedsLayout()
        return page

    def pushed_native_layout(self, container):
        # UIKit can report safe-area changes after Toga detaches a popped page.
        if container.content is None:
            return
        bind_page(container)
        previous = page_edges(container)
        bar = self.nav_controller.navigationBar.frame
        bar_bottom = bar.origin.y + bar.size.height
        container.top_inset = bar_bottom
        container.allow_top_blur = True
        apply_safe_area(container, self.interface.safe_mode)
        apply_bleed(self, container)

        if previous != page_edges(container):
            container.last_refreshed_size = None

        # Toga remeasures the bar immediately before refreshing. Only delegate
        # when that measurement preserves the final top edge.
        if not container.bleed_top and container.top_inset == bar_bottom:
            return super().pushed_native_layout(container)

        size = container.width, container.height
        if size != container.last_refreshed_size:
            container.last_refreshed_size = size
            container.content.interface.refresh()
