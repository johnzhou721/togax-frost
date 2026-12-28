"""Top bleed for the standard iOS navigation stack."""

from toga_iOS.scaffolds.base import Scaffold as TogaScaffold

from .appearance import apply_bleed


class Scaffold(TogaScaffold):
    def refresh_bleed(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def notify_resize(self, container):
        if apply_bleed(
            container, self.interface.bleed_top, hidden_root=self.navigation_bar_hidden
        ):
            self.last_refreshed_size = None
        super().notify_resize(container)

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
        detail = getattr(container, "detail_container", None)
        override = detail.detail_bleed_top if detail is not None else None
        bleed = self.interface.bleed_top if override is None else override
        bar = self.nav_controller.navigationBar.frame
        container.top_inset = bar.origin.y + bar.size.height
        if apply_bleed(container, bleed):
            container.last_refreshed_size = None
        if not container.bleed_top:
            return super().pushed_native_layout(container)

        container.scaffold_page = container
        size = (container.width, container.height, container.original_top_inset)
        if size != container.last_refreshed_size:
            container.last_refreshed_size = size
            container.content.interface.refresh()
