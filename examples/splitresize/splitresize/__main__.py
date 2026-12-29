"""UIKit split-view resize reproduction. Briefcase calls UIApplicationMain."""

from ctypes import c_bool
from time import sleep

from rubicon.objc import (
    NSInteger,
    ObjCClass,
    ObjCProtocol,
    objc_method,
    objc_property,
    send_super,
)

UIResponder = ObjCClass("UIResponder")
UITableViewController = ObjCClass("UITableViewController")
UINavigationController = ObjCClass("UINavigationController")
UIColor = ObjCClass("UIColor")
UIColor.declare_class_property("systemIndigoColor")
UIColor.declare_class_property("whiteColor")

DOUBLE_COLUMN = 1
ONE_BESIDE_SECONDARY = 2
PRIMARY, SECONDARY = 0, 2


def cell_for(table, text):
    cell = table.dequeueReusableCellWithIdentifier("row")
    if cell is None:
        cell = (
            ObjCClass("UITableViewCell")
            .alloc()
            .initWithStyle_reuseIdentifier_(0, "row")
        )
    cell.textLabel.text = text
    return cell


class ResizeLibrary(UITableViewController):
    @objc_method
    def viewDidLoad(self) -> None:
        send_super(__class__, self, "viewDidLoad")
        path = ObjCClass("NSIndexPath").indexPathForRow_inSection_(0, 0)
        self.tableView.selectRowAtIndexPath_animated_scrollPosition_(path, False, 0)

    @objc_method
    def viewWillAppear_(self, animated: bool) -> None:
        self.clearsSelectionOnViewWillAppear = self.splitViewController.isCollapsed()
        send_super(
            __class__,
            self,
            "viewWillAppear:",
            animated,
            restype=None,
            argtypes=[c_bool],
        )

    @objc_method
    def tableView_numberOfRowsInSection_(self, table, section: NSInteger) -> NSInteger:
        return 1

    @objc_method
    def tableView_cellForRowAtIndexPath_(self, table, path):
        return cell_for(table, "Color studies")

    @objc_method
    def tableView_didSelectRowAtIndexPath_(self, table, path) -> None:
        self.splitViewController.showColumn(SECONDARY)


MODES = ("Open Dusk", "Open Dusk with 1536 labels", "Open Dusk with a 1 s stall")


class ResizeGallery(UITableViewController):
    @objc_method
    def tableView_numberOfRowsInSection_(self, table, section: NSInteger) -> NSInteger:
        return len(MODES)

    @objc_method
    def tableView_cellForRowAtIndexPath_(self, table, path):
        return cell_for(table, MODES[path.row])

    @objc_method
    def tableView_didSelectRowAtIndexPath_(self, table, path) -> None:
        study = ObjCClass("UIViewController").alloc().init()
        study.title = "Dusk"
        study.view.backgroundColor = UIColor.systemIndigoColor
        self.navigationController.pushViewController_animated_(study, True)

        # Do the work after starting the push so resize events can queue
        # before UIKit has completed the navigation transition.
        if path.row == 1:
            add_grid(study.view)
        elif path.row == 2:
            sleep(1)


def add_grid(view):
    label_class = ObjCClass("UILabel")
    constraints = []
    for row in range(48):
        for column in range(32):
            label = label_class.alloc().init()
            label.translatesAutoresizingMaskIntoConstraints = False
            label.text = f"{row + 1}.{column + 1}"
            label.textColor = UIColor.whiteColor
            view.addSubview(label)
            constraints.extend(
                [
                    label.leadingAnchor.constraintEqualToAnchor_constant_(
                        view.leadingAnchor, column * 80 + 8
                    ),
                    label.topAnchor.constraintEqualToAnchor_constant_(
                        view.safeAreaLayoutGuide.topAnchor, row * 36
                    ),
                    label.widthAnchor.constraintEqualToConstant(80),
                    label.heightAnchor.constraintEqualToConstant(36),
                ]
            )
    ObjCClass("NSLayoutConstraint").activateConstraints(constraints)
    view.layoutIfNeeded()


class LibrarySplit(ObjCClass("UISplitViewController")):
    @objc_method
    def splitViewController_topColumnForCollapsingToProposedTopColumn_(
        self, split, proposed: NSInteger
    ) -> NSInteger:
        return SECONDARY


class PythonSceneDelegate(
    UIResponder, protocols=(ObjCProtocol("UIWindowSceneDelegate"),)
):
    window = objc_property()

    @objc_method
    def scene_willConnectToSession_options_(self, scene, session, options) -> None:
        split = LibrarySplit.alloc().initWithStyle(DOUBLE_COLUMN)
        split.delegate = split
        split.preferredDisplayMode = ONE_BESIDE_SECONDARY
        for column, root, title in (
            (PRIMARY, ResizeLibrary, "Library"),
            (SECONDARY, ResizeGallery, "Color studies"),
        ):
            page = root.alloc().init()
            page.title = title
            nav = UINavigationController.alloc().initWithRootViewController(page)
            split.setViewController_forColumn_(nav, column)

        self.window = ObjCClass("UIWindow").alloc().initWithWindowScene(scene)
        self.window.rootViewController = split
        self.window.makeKeyAndVisible()


class PythonAppDelegate(UIResponder):
    @objc_method
    def application_configurationForConnectingSceneSession_options_(
        self, application, session, options
    ):
        config = (
            ObjCClass("UISceneConfiguration")
            .alloc()
            .initWithName_sessionRole_("Default Configuration", session.role)
        )
        config.delegateClass = PythonSceneDelegate
        return config
