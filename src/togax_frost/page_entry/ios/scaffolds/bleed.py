"""Top bleed for the standard iOS navigation stack."""

from toga_iOS.scaffolds.base import Scaffold as TogaScaffold

from .appearance import apply_bleed, page_edges_changed
from .base import bind_page, toga_notify_resize
from .safe_area import apply_safe_area


class Scaffold(TogaScaffold):
    def refresh_layout(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def apply_page_edges(self, container):
        apply_safe_area(container, self.interface.safe_mode)
        apply_bleed(self, container)
        return page_edges_changed(container)

    def notify_resize(self, container):
        bind_page(container)
        container.allow_top_blur = not self.navigation_bar_hidden
        if self.apply_page_edges(container):
            self.last_refreshed_size = None
        toga_notify_resize(self, container)

    def notify_pushed_resize(self, container):
        if self.apply_page_edges(container):
            container.last_refreshed_size = None
        super().notify_pushed_resize(container)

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
