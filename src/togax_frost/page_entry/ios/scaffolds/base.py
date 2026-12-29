"""Register one iOS implementation for Toga and PageEntry scaffolds."""

import toga
from toga_iOS.scaffolds.base import Scaffold as TogaScaffold

from .appearance import apply_bleed, page_edges_changed
from .safe_area import apply_safe_area


def bind_page(page):
    """Native layout can run before push returns. Only pages own themselves."""
    if page.scaffold_page is None:
        page.scaffold_page = page
        return True
    assert page.scaffold_page is page
    return False


@toga.register_impl("Scaffold")
class Scaffold(TogaScaffold):
    def __init__(self, interface):
        super().__init__(interface)
        bind_page(self.container)

    def push(self, widget, title, on_pop):
        page = super().push(widget, title, on_pop)
        bind_page(page)
        return page

    def refresh_layout(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def apply_page_edges(self, container):
        if hasattr(self.interface, "safe_mode"):
            apply_safe_area(container, self.interface.safe_mode)
        if hasattr(self.interface, "bleed_top"):
            apply_bleed(self, container)
        return page_edges_changed(container)

    def notify_resize(self, container):
        bind_page(container)
        container.allow_top_blur = not self.navigation_bar_hidden
        if self.apply_page_edges(container):
            self.last_refreshed_size = None
        super().notify_resize(container)

    def notify_pushed_resize(self, container):
        # UIKit can report safe-area changes after Toga detaches a popped page.
        if container.content is None:
            return
        bind_page(container)
        container.allow_top_blur = True
        if self.apply_page_edges(container):
            container.last_refreshed_size = None
        super().notify_pushed_resize(container)

    def push_detail(self, detail):
        page = self.push(
            detail.interface.detail._impl,
            title=detail.interface.detail_title,
            on_pop=detail.detail_hidden,
        )
        page.detail_container = detail.interface
        # UIKit may have laid out the page before push returned.
        page.native.setNeedsLayout()
        return page
