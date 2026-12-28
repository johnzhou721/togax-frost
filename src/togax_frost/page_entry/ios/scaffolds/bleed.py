"""Top bleed for the standard iOS navigation stack."""

from toga_iOS.container import ControlledContainer
from toga_iOS.libs import UIColor
from toga_iOS.scaffolds.base import Scaffold as TogaScaffold


class Scaffold(TogaScaffold):
    def refresh_bleed(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def notify_resize(self, container):
        # Toga has measured the root's navigation or status bar by now.
        # Preserve the measured bar edge for legacy embedded scrollers,
        # even when the page itself starts at the top of the window.
        bar_bottom = 0 if self.navigation_bar_hidden else container.top_inset
        if container.bleed_bar_bottom != bar_bottom:
            container.bleed_bar_bottom = bar_bottom
            self.last_refreshed_size = None
        if container.bleed_top != self.interface.bleed_top:
            self.last_refreshed_size = None
        container.bleed_top = self.interface.bleed_top
        if container.bleed_top:
            container.top_inset = 0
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
        if container.bleed_top != self.interface.bleed_top:
            self.last_refreshed_size = None
        bleed = self.interface.bleed_top if override is None else override
        if container.bleed_top != bleed:
            container.last_refreshed_size = None
        container.bleed_top = bleed
        if not container.bleed_top:
            return super().pushed_native_layout(container)

        container.scaffold_page = container
        container.allow_top_blur = False
        container.top_inset = 0
        bar = self.nav_controller.navigationBar.frame
        container.bleed_bar_bottom = bar.origin.y + bar.size.height
        size = (container.width, container.height, container.bleed_bar_bottom)
        if size != container.last_refreshed_size:
            container.last_refreshed_size = size
            container.content.interface.refresh()
