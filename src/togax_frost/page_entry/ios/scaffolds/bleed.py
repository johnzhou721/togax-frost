"""Top bleed for the standard iOS navigation stack.

Toga caches (width, height) in last_refreshed_size. Bleeding pages also cache
original_top_inset because the bar can change height without changing the
viewport size. The root and pushed pages use the same rule.
"""

from toga_iOS.scaffolds.base import Scaffold as TogaScaffold

from .appearance import apply_bleed
from .safe_area import apply_safe_area, restore_edges


class Scaffold(TogaScaffold):
    def refresh_layout(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def on_native_layout(self, container):
        restore_edges(container)
        super().on_native_layout(container)

    def measure_page(self, page):
        page.allow_top_blur = (
            page is not self.container or not self.navigation_bar_hidden
        )
        if self.interface.safe_mode:
            apply_safe_area(page)
        return apply_bleed(self, page)

    def notify_resize(self, container):
        size = self.measure_page(container)
        if size != self.last_refreshed_size:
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
        restore_edges(container)
        bar = self.nav_controller.navigationBar.frame
        container.top_inset = bar.origin.y + bar.size.height
        size = self.measure_page(container)
        if size != container.last_refreshed_size:
            container.last_refreshed_size = size
            container.content.interface.refresh()
