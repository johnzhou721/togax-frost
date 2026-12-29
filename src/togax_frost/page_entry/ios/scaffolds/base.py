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

    def apply_page_edges(self, page):
        # The parent measures top_inset. Pushed pages always show the bar.
        hidden_root = page is self.container and self.navigation_bar_hidden
        page.allow_top_blur = not hidden_root
        page.relay_top = False

        page.bottom_inset = 0
        page.allow_bottom_blur = False
        page.relay_bottom = False

        page.left_inset = 0
        page.allow_left_blur = False
        page.relay_left = False

        page.right_inset = 0
        page.allow_right_blur = False
        page.relay_right = False

        if hasattr(self.interface, "safe_mode"):
            apply_safe_area(page, self.interface.safe_mode)
        if hasattr(self.interface, "bleed_top"):
            apply_bleed(self, page)
        return page_edges_changed(page)

    def notify_resize(self, container):
        bind_page(container)
        if self.apply_page_edges(container):
            self.last_refreshed_size = None
        super().notify_resize(container)

    def notify_pushed_resize(self, container):
        # UIKit can report safe-area changes after Toga detaches a popped page.
        if container.content is None:
            return
        bind_page(container)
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
