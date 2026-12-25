"""An example-local Toga scaffold with a fixed primary column."""

from rubicon.objc import (
    NSInteger,
    NSObject,
    ObjCClass,
    objc_method,
    objc_property,
    send_super,
)

import toga
from toga_iOS.libs import (
    NSIndexPath,
    UINavigationController,
    UITableViewCell,
    UITableViewCellStyleDefault,
    UITableViewController,
    UITableViewScrollPositionNone,
    UIViewController,
)
from toga_iOS.scaffolds.base import Scaffold

# UISplitViewControllerStyle, UISplitViewControllerColumn and display mode.
DOUBLE_COLUMN = 1
PRIMARY = 0
SECONDARY = 2
COMPACT = 3
ONE_BESIDE_SECONDARY = 2
COMPACT = 3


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
        split = self.splitViewController
        if split.isCollapsed():
            split.impl.open_gallery()
        else:
            split.showColumn(SECONDARY)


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
    def splitViewControllerDidCollapse_(self, split) -> None:
        self.impl.update_columns()

    @objc_method
    def splitViewControllerDidExpand_(self, split) -> None:
        self.impl.update_columns()


class SidebarNavigationDelegate(NSObject):
    impl = objc_property(object, weak=True)

    # Mirror Toga's navigation delegate, keeping the stack on its current
    # bar throughout a push, pop or cancelled interactive gesture.
    @objc_method
    def navigationController_willShowViewController_animated_(
        self, navigation, controller, animated: bool
    ) -> None:
        owner = self.impl
        if owner and navigation == owner.secondary.nav_controller:
            owner.navigating = animated
            owner.secondary.update_navigation_bar(controller)

    @objc_method
    def navigationController_didShowViewController_animated_(
        self, navigation, controller, animated: bool
    ) -> None:
        owner = self.impl
        if owner and navigation == owner.secondary.nav_controller:
            owner.navigating = False
            owner.secondary.update_navigation_bar(controller)
            owner.secondary.drop_popped_containers()
            # Finish UIKit's delegate callback before changing either stack.
            owner.schedule_handoff()


class ContentNavigation(Scaffold):
    """Keep Toga's native navigation stack, including DetailContainer pushes."""

    def drop_popped_containers(self):
        # The compact stack has an extra Library screen at its root.
        # Its depth no longer tells us which secondary pages are still present.
        controllers = self.nav_controller.viewControllers
        while self.pushed_containers:
            page = self.pushed_containers[-1]
            if page.controller in controllers:
                break
            self.pushed_containers.pop()
            page.content = None
            page.on_pop()

    def pop_to_root(self):
        # The gallery is the logical root even when Library precedes it.
        if self.container.controller in self.nav_controller.viewControllers:
            self.nav_controller.popToViewController(
                self.container.controller, animated=False
            )
            self.drop_popped_containers()

    def update_insets(self, page):
        # Use the actual safe area. A tiled column may already exclude the sidebar.
        safe = page.native.safeAreaInsets
        page.left_inset = safe.left
        page.right_inset = safe.right

    def on_native_layout(self, container):
        self.update_insets(container)
        super().on_native_layout(container)

    def pushed_native_layout(self, container):
        self.update_insets(container)
        super().pushed_native_layout(container)


class SplitView:
    def __init__(self, interface):
        self.interface = interface
        self._column_state = None
        # Toga installs nav_controller as the window's root view controller.
        # Keep the navigation controller for the secondary column separate.
        split = self.nav_controller = LibrarySplitViewController.alloc().initWithStyle(
            DOUBLE_COLUMN
        )
        self.secondary = ContentNavigation(interface)
        self.secondary.split = split
        self.expanded = self.secondary.nav_controller
        self.navigating = False
        self._handoff_pending = False
        # An explicit compact column prevents UIKit from pushing the entire
        # secondary navigation controller onto the primary during collapse.
        self.placeholder = UIViewController.alloc().init()
        self.library = LibrarySidebar.alloc().init()
        self.library.title = "Library"
        self.compact = UINavigationController.alloc().initWithRootViewController(
            self.library
        )
        sidebar = LibrarySidebar.alloc().init()
        sidebar.title = "Library"
        split.impl = self
        split.delegate = split
        split.preferredDisplayMode = ONE_BESIDE_SECONDARY
        self.navigation_delegate = SidebarNavigationDelegate.alloc().init()
        self.navigation_delegate.impl = self
        self.expanded.delegate = self.navigation_delegate
        split.setViewController(self.compact, forColumn=COMPACT)
        split.setViewController(sidebar, forColumn=PRIMARY)
        split.setViewController(self.expanded, forColumn=SECONDARY)

    def open_gallery(self):
        if (
            not self.navigating
            and self.secondary.nav_controller == self.compact
            and self.compact.topViewController == self.library
        ):
            self.compact.pushViewController(
                self.secondary.container.controller, animated=True
            )

    def schedule_handoff(self):
        if self.navigating or self._handoff_pending:
            return
        if self.nav_controller.isCollapsed() != (
            self.secondary.nav_controller == self.compact
        ):
            self._handoff_pending = True
            toga.App.app.loop.call_soon(self.handoff)

    def handoff(self):
        self._handoff_pending = False
        # A resize can reverse direction before the navigation animation ends.
        collapsed = self.nav_controller.isCollapsed()
        source = self.secondary.nav_controller
        target = self.compact if collapsed else self.expanded
        if self.navigating or source == target:
            return

        # Retain the actual Toga pages and scroll positions. Release their
        # navigation items from the old bar before attaching them to the new
        # one. A handoff must never trigger DetailContainer's pop cleanup.
        pages = [self.secondary.container, *self.secondary.pushed_containers]
        controllers = [page.controller for page in pages]
        source.delegate = None
        source.setViewControllers(
            [self.placeholder] if collapsed else [self.library], animated=False
        )
        self.secondary.nav_controller = target
        if collapsed:
            controllers.insert(0, self.library)
        target.setViewControllers(controllers, animated=False)
        target.delegate = self.navigation_delegate
        self.layout_pages()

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
            self.schedule_handoff()
            self.layout_pages()

    def layout_pages(self):
        for page in [self.secondary.container, *self.secondary.pushed_containers]:
            page.native.setNeedsLayout()

    @property
    def title(self):
        return self.secondary.title

    @title.setter
    def title(self, value):
        self.secondary.title = value

    @property
    def navigation_bar_hidden(self):
        return self.secondary.navigation_bar_hidden

    @navigation_bar_hidden.setter
    def navigation_bar_hidden(self, value):
        self.secondary.navigation_bar_hidden = value

    @property
    def current_container(self):
        return self.secondary.current_container

    def set_content(self, widget):
        self.secondary.set_content(widget)

    def refresh(self):
        self.secondary.refresh()

    def push(self, widget, title, on_pop):
        # A repeated selection replaces the visible detail in set_detail()
        # before Toga asks the scaffold to show it again.
        self.secondary.drop_popped_containers()
        page = self.secondary.current_container
        if page is not self.secondary.container and page.content is widget:
            return page
        return self.secondary.push(widget, title, on_pop)

    def pop(self):
        self.secondary.pop()

    def pop_to_root(self):
        self.secondary.pop_to_root()


class SplitScaffold(toga.Scaffold):
    """Display the scaffold's content in the navigable secondary column."""

    def _create(self):
        return SplitView(self)
