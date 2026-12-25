"""An example-local Toga scaffold with a fixed primary column."""

import weakref

from rubicon.objc import (
    CGSize,
    NSInteger,
    ObjCClass,
    objc_id,
    objc_method,
    objc_property,
    send_super,
)

import toga
from toga_iOS.libs import (
    NSIndexPath,
    UITableViewCell,
    UITableViewCellStyleDefault,
    UITableViewController,
    UITableViewScrollPositionNone,
)
from toga_iOS.scaffolds.base import Scaffold

# UISplitViewControllerStyle, UISplitViewControllerColumn and display mode.
DOUBLE_COLUMN = 1
PRIMARY = 0
SECONDARY = 2
ONE_BESIDE_SECONDARY = 2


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
    def viewWillTransitionToSize_withTransitionCoordinator_(
        self, size: CGSize, coordinator
    ) -> None:
        send_super(
            __class__,
            self,
            "viewWillTransitionToSize:withTransitionCoordinator:",
            size,
            coordinator,
            restype=None,
            argtypes=[CGSize, objc_id],
        )
        if self.impl is None:
            return

        # UIKit owns the sidebar animation. Use its transition geometry rather
        # than inferring the secondary column's width from the window size.
        owner = weakref.ref(self.impl)

        def layout_alongside_transition(context: objc_id) -> None:
            if (impl := owner()) is not None:
                impl.current_container.native.setNeedsLayout()
                impl.nav_controller.view.setNeedsLayout()
                impl.nav_controller.view.layoutIfNeeded()

        coordinator.animateAlongsideTransition(
            layout_alongside_transition, completion=None
        )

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


class ContentNavigation(Scaffold):
    """Keep Toga's native navigation stack, including DetailContainer pushes."""

    def drop_popped_containers(self):
        # UIKit can add the primary column to a compact navigation stack.
        # Its depth no longer tells us which secondary pages are still present.
        controllers = self.nav_controller.viewControllers
        while self.pushed_containers:
            page = self.pushed_containers[-1]
            if page.controller in controllers:
                break
            self.pushed_containers.pop()
            page.content = None
            page.on_pop()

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
        sidebar = LibrarySidebar.alloc().init()
        sidebar.title = "Library"
        split.impl = self
        split.delegate = split
        split.preferredDisplayMode = ONE_BESIDE_SECONDARY
        split.setViewController(sidebar, forColumn=PRIMARY)
        split.setViewController(self.secondary.nav_controller, forColumn=SECONDARY)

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
        for page in [self.secondary.container, *self.secondary.pushed_containers]:
            page.native.setNeedsLayout()
            # Apply pending constraints during UIKit's column transition.
            page.native.layoutIfNeeded()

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
