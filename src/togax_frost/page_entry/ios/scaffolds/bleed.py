"""Top bleed for the standard iOS navigation stack."""

from toga_iOS.scaffolds.base import Scaffold as TogaScaffold

from .appearance import apply_bleed, page_edges
from .safe_area import apply_safe_area


class Scaffold(TogaScaffold):
    def refresh_layout(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def notify_resize(self, container):
        previous = page_edges(container)
        container.allow_top_blur = not self.navigation_bar_hidden
        apply_safe_area(container, self.interface.safe_mode)
        apply_bleed(self, container)

        size = container.width, container.height
        if size != self.last_refreshed_size or previous != page_edges(container):
            self.last_refreshed_size = size
            self.window.interface.on_resize()
            self.refresh()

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
        previous = page_edges(container)
        bar = self.nav_controller.navigationBar.frame
        container.top_inset = bar.origin.y + bar.size.height
        container.allow_top_blur = True
        apply_safe_area(container, self.interface.safe_mode)
        apply_bleed(self, container)

        size = container.width, container.height
        if size != container.last_refreshed_size or previous != page_edges(container):
            container.last_refreshed_size = size
            container.content.interface.refresh()
