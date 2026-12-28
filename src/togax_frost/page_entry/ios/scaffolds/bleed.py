"""Top bleed for the standard iOS navigation stack."""

from toga_iOS.container import ControlledContainer
from toga_iOS.libs import UIColor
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
        # Install the override before UIKit can synchronously lay out the
        # incoming screen. Both pages can be laid out during interactive Back.
        page = ControlledContainer(
            on_refresh=self.pushed_content_refreshed,
            on_native_layout=self.pushed_native_layout,
        )
        page.scaffold_page = page
        page.bleed_source = detail.interface
        page.last_refreshed_size = None
        page.native.backgroundColor = UIColor.systemBackgroundColor()
        page.on_pop = detail.detail_hidden
        page.content = detail.interface.detail._impl
        page.controller.title = detail.interface.detail_title
        self.pushed_containers.append(page)
        self.nav_controller.pushViewController(page.controller, animated=True)
        return page

    def pushed_native_layout(self, container):
        source = getattr(container, "bleed_source", None)
        override = source.detail_bleed_top if source is not None else None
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
