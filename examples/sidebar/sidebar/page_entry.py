"""Opt the example's secondary navigation stack into sidebar underlap."""

import toga
from togax_frost.page_entry.ios.scaffolds.appearance import (
    apply_bleed,
    page_edges_changed,
)
from togax_frost.page_entry.ios.scaffolds.base import bind_page
from togax_frost.page_entry.ios.scaffolds.safe_area import apply_safe_area

from .scaffold import (
    SplitScaffold as TogaSplitScaffold,
    SplitScaffoldImpl as TogaSplitScaffoldImpl,
)


@toga.register_impl("SplitScaffold")
class SplitScaffoldImpl(TogaSplitScaffoldImpl):
    def apply_page_edges(self, page):
        # The parent measures the top and both sides. Pushed pages always show the bar.
        hidden_root = page is self.container and self.navigation_bar_hidden
        page.allow_top_blur = not hidden_root
        page.relay_top = False

        page.bottom_inset = 0
        page.allow_bottom_blur = False
        page.relay_bottom = False

        page.allow_left_blur = page.left_inset > 0
        page.relay_left = page.allow_left_blur

        page.allow_right_blur = page.right_inset > 0
        page.relay_right = page.allow_right_blur

        if hasattr(self.interface, "safe_mode"):
            apply_safe_area(page, self.interface.safe_mode)
        if hasattr(self.interface, "bleed_top"):
            apply_bleed(self, page)
        if page_edges_changed(page):
            page.last_refreshed_layout = None

    def notify_resize(self, page):
        bind_page(page)
        self.apply_page_edges(page)
        super().notify_resize(page)

    def notify_pushed_resize(self, page):
        bind_page(page)
        self.apply_page_edges(page)
        super().notify_pushed_resize(page)

    def push_detail(self, detail):
        page = self.push(
            detail.interface.detail._impl,
            detail.interface.detail_title,
            detail.detail_hidden,
        )
        page.detail_container = detail.interface
        page.native.setNeedsLayout()
        return page


class SplitScaffold(TogaSplitScaffold):
    """Opt into per-page top bleed on the split scaffold."""

    def __init__(self, content=None, *, safe_mode=True, bleed_top=False):
        self._safe_mode = bool(safe_mode)
        self._bleed_top = bool(bleed_top)
        super().__init__(content)

    @property
    def safe_mode(self):
        return self._safe_mode

    @safe_mode.setter
    def safe_mode(self, value):
        self._safe_mode = bool(value)
        self._impl.layout_pages()

    @property
    def bleed_top(self):
        return self._bleed_top

    @bleed_top.setter
    def bleed_top(self, value):
        self._bleed_top = bool(value)
        self._impl.layout_pages()
