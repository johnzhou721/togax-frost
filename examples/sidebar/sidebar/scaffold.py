"""An example-local Toga scaffold with a fixed primary column."""

from rubicon.objc import NSInteger, ObjCClass, objc_method, objc_property, send_super

from toga.scaffolds.base import BaseScaffold
from toga_iOS.container import ControlledContainer
from toga_iOS.libs import (
    NSIndexPath,
    UIColor,
    UINavigationController,
    UITableViewCell,
    UITableViewCellStyleDefault,
    UITableViewController,
    UITableViewScrollPositionNone,
)
from toga_iOS.scaffolds.base import TogaNavigationController
from togax_frost.libs.ios import supports_liquid_glass
from togax_frost.libs.uikit import UIUserInterfaceLayoutDirectionRightToLeft

# UISplitViewControllerStyle, UISplitViewControllerColumn and display mode.
DOUBLE_COLUMN = 1
PRIMARY = 0
SECONDARY = 2
ONE_BESIDE_SECONDARY = 2


# UIUserInterfaceSizeClassRegular and UISplitViewControllerLayoutEnvironmentExpanded.
REGULAR = 2
EXPANDED = 1


def sidebar_visible(split, traits):
    # The split layout environment is specific to the child column. A regular
    # size class alone doesn't guarantee a visible sidebar (e.g. multitasking).
    return (
        supports_liquid_glass()
        and split.traitCollection.horizontalSizeClass == REGULAR
        and traits.splitViewControllerLayoutEnvironment == EXPANDED
        and not split.isCollapsed()
        and split.displayMode == ONE_BESIDE_SECONDARY
        and split.isShowingColumn(PRIMARY)
    )


class LibrarySidebar(UITableViewController):
    @objc_method
    def tableView_numberOfRowsInSection_(self, table, section: NSInteger) -> NSInteger:
        return 1

    @objc_method
    def tableView_cellForRowAtIndexPath_(self, table, path):
        cell = table.dequeueReusableCellWithIdentifier("collection")
        if cell is None:
            cell = UITableViewCell.alloc().initWithStyle(
                UITableViewCellStyleDefault, reuseIdentifier="collection"
            )
        cell.textLabel.text = "Color studies"
        return cell

    @objc_method
    def viewDidLoad(self) -> None:
        send_super(__class__, self, "viewDidLoad")
        self.clearsSelectionOnViewWillAppear = False
        self.tableView.selectRowAtIndexPath(
            NSIndexPath.indexPathForRow(0, inSection=0),
            animated=False,
            scrollPosition=UITableViewScrollPositionNone,
        )

    @objc_method
    def tableView_didSelectRowAtIndexPath_(self, table, path) -> None:
        # UIKit pushes the secondary column when the split is collapsed.
        self.splitViewController.showColumn(SECONDARY)


class LibrarySplitViewController(ObjCClass("UISplitViewController")):
    impl = objc_property(object, weak=True)

    @objc_method
    def viewDidLayoutSubviews(self) -> None:
        send_super(__class__, self, "viewDidLayoutSubviews")
        if self.impl is not None:
            self.impl.update_columns()

    @objc_method
    def splitViewController_didShowColumn_(self, split, column: NSInteger) -> None:
        self.impl.layout_pages()

    @objc_method
    def splitViewController_didHideColumn_(self, split, column: NSInteger) -> None:
        self.impl.layout_pages()

    @objc_method
    def splitViewController_topColumnForCollapsingToProposedTopColumn_(
        self, split, proposed: NSInteger
    ) -> NSInteger:
        # The only library item is already selected.
        return SECONDARY


class SplitScaffoldImpl:
    def __init__(self, interface):
        self.interface = interface
        self._column_state = None
        # Toga installs nav_controller as the window's root view controller.
        # Keep the navigation controller for the secondary column separate.
        split = self.nav_controller = LibrarySplitViewController.alloc().initWithStyle(
            DOUBLE_COLUMN
        )
        self._navigation_bar_hidden = False
        self.pushed_containers = []
        self.container = self.create_page()
        self.secondary = TogaNavigationController.alloc().initWithRootViewController(
            self.container.controller
        )
        self.secondary.impl = self
        self.secondary.delegate = self.secondary
        sidebar = LibrarySidebar.alloc().init()
        sidebar.title = "Library"
        split.impl = self
        split.delegate = split
        split.preferredDisplayMode = ONE_BESIDE_SECONDARY
        # Give each column its own stack and let UIKit manage compact navigation.
        primary = UINavigationController.alloc().initWithRootViewController(sidebar)
        split.setViewController(primary, forColumn=PRIMARY)
        split.setViewController(self.secondary, forColumn=SECONDARY)

    def update_columns(self):
        # A change of display mode can leave the content size unchanged.
        split = self.nav_controller
        state = (
            split.traitCollection.horizontalSizeClass,
            split.isCollapsed(),
            split.displayMode,
        )
        if self._column_state != state:
            self._column_state = state
            self.layout_pages()

    def layout_pages(self):
        for page in [self.container, *self.pushed_containers]:
            page.native.setNeedsLayout()

    def create_page(self, *, pushed=False):
        page = ControlledContainer(
            on_refresh=self.content_refreshed,
            on_native_layout=self.pushed_native_layout
            if pushed
            else self.on_native_layout,
        )
        page.last_refreshed_layout = None
        return page

    def content_refreshed(self, page):
        if page is self.container and page.content is not None:
            layout = page.content.interface.layout
            if 0 < page.width < layout.min_width or 0 < page.height < layout.min_height:
                print(f"Sidebar content exceeds size {(page.width, page.height)}")

    def measure_page(self, page):
        """Measure the navigation bar and any sidebar covering this page."""
        hidden_root = page is self.container and self.navigation_bar_hidden
        safe = page.native.safeAreaInsets
        if not hidden_root:
            frame = self.secondary.navigationBar.frame
            # FIXME: Unlike upstream Toga, handle an offscreen secondary bar
            # during collapse. See the Sidebar README for the iOS 18 repro.
            bar_bottom = frame.origin.y + frame.size.height
            page.top_inset = bar_bottom if bar_bottom > 0 else safe.top
        else:
            # Keep upstream's hidden-bar rule. Rounded iPad window corners can
            # contribute to safe.top even when the status bar is outside the window.
            page.top_inset = 0
            window = self.interface.window
            if window:
                manager = window._impl.native.windowScene.statusBarManager
                height = manager.statusBarFrame.size.height
                if safe.top >= height:
                    page.top_inset = height

        # Measure both sides on every pass so collapse or a direction change
        # clears the space reserved by the previous sidebar.
        split = self.nav_controller
        visible = sidebar_visible(split, page.native.traitCollection)
        rtl = (
            split.view.effectiveUserInterfaceLayoutDirection
            == UIUserInterfaceLayoutDirectionRightToLeft
        )
        page.left_inset = safe.left if visible and not rtl else 0
        page.right_inset = safe.right if visible and rtl else 0

    def on_native_layout(self, page):
        self.measure_page(page)
        self.notify_resize(page)

    def pushed_native_layout(self, page):
        if page.content is None:
            return
        self.measure_page(page)
        self.notify_pushed_resize(page)

    def notify_resize(self, page):
        self._refresh_page(page)

    def notify_pushed_resize(self, page):
        self._refresh_page(page)

    def _refresh_page(self, page):
        # A sidebar can change sides without changing the available size.
        layout = page.width, page.height, page.left_inset, page.right_inset
        if page.content is None or layout == page.last_refreshed_layout:
            return
        page.last_refreshed_layout = layout
        if page is self.container and self.interface.window:
            self.interface.window.on_resize()
        page.content.interface.refresh()

    @property
    def title(self):
        return self.container.controller.title

    @title.setter
    def title(self, value):
        self.container.controller.title = value

    @property
    def navigation_bar_hidden(self):
        return self._navigation_bar_hidden

    @navigation_bar_hidden.setter
    def navigation_bar_hidden(self, value):
        self._navigation_bar_hidden = value
        self.update_navigation_bar(self.current_container.controller)

    def update_navigation_bar(self, controller):
        self.secondary.setNavigationBarHidden(
            self.navigation_bar_hidden and controller == self.container.controller,
            animated=True,
        )

    @property
    def current_container(self):
        return self.pushed_containers[-1] if self.pushed_containers else self.container

    def set_content(self, widget):
        self.pop_to_root()
        self.container.content = widget

    def refresh(self):
        if self.container.content is not None:
            self.container.content.interface.refresh()

    def push(self, widget, title, on_pop):
        self.drop_popped_containers()
        page = self.current_container
        if page is not self.container and page.content is widget:
            return page
        page = self.create_page(pushed=True)
        page.native.backgroundColor = UIColor.systemBackgroundColor()
        page.on_pop = on_pop
        page.controller.title = title
        page.content = widget
        self.pushed_containers.append(page)
        self.secondary.pushViewController(page.controller, animated=True)
        return page

    def pop(self):
        self.secondary.popViewControllerAnimated(True)

    def pop_to_root(self):
        self.secondary.popToRootViewControllerAnimated(False)
        self.drop_popped_containers()

    def drop_popped_containers(self):
        # UIKit can add the primary column to a compact navigation stack.
        # Its depth no longer tells us which secondary pages are still present.
        controllers = self.secondary.viewControllers
        while self.pushed_containers:
            page = self.pushed_containers[-1]
            if page.controller in controllers:
                break
            self.pushed_containers.pop()
            page.content = None
            page.on_pop()


class SplitScaffold(BaseScaffold):
    """Display content in the navigable secondary column."""

    def __init__(self, content=None):
        self._content = None
        super().__init__()
        self.content = content

    def _create(self):
        # The standalone example has no installed backend entry point.
        try:
            impl = self.factory.SplitScaffold
        except NotImplementedError:
            impl = SplitScaffoldImpl
        return impl(self)

    @property
    def content(self):
        return self._content

    @content.setter
    def content(self, value):
        if value is self._content:
            return
        if value is not None:
            if value.parent is not None:
                value.parent.remove(value)
            if value.scaffold is not None:
                value.scaffold.content = None
        if self._content is not None:
            self._content.window = None
            self._content.app = None
            self._content.scaffold = None
        self._content = value
        if value is not None:
            value.scaffold = self
            value.window = self.window
            value.app = self.app
        self._impl.set_content(value._impl if value is not None else None)
        self.refresh()

    @BaseScaffold.window.setter
    def window(self, value):
        BaseScaffold.window.fset(self, value)
        if self.content is not None:
            self.content.window = value

    @BaseScaffold.app.setter
    def app(self, value):
        BaseScaffold.app.fset(self, value)
        if self.content is not None:
            self.content.app = value
