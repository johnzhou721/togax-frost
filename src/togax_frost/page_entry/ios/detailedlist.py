"""Swipe handling for Frost lists that extend under navigation chrome."""

from rubicon.objc import (
    SEL,
    NSObject,
    ObjCClass,
    objc_method,
    objc_property,
    send_super,
)

from toga_iOS.libs import (
    UITableViewCell,
    UITableViewCellSeparatorStyleNone,
    UITableViewCellStyleSubtitle,
)
from toga_iOS.widgets import detailedlist

from .base import _NavigationEdge

UIPanGestureRecognizer = ObjCClass("UIPanGestureRecognizer")
PAN_BEGAN = 1
PAN_ENDED = 3
PAN_CANCELLED = 4
SELECTION_DELAY = 0.015


class FrostTableViewController(detailedlist.TogaTableViewController):
    panActive = objc_property(bool)
    rowEditing = objc_property(bool)

    @objc_method
    def viewSafeAreaInsetsDidChange(self) -> None:
        send_super(__class__, self, "viewSafeAreaInsetsDidChange")
        # An exposed row action can stay pinned to the old safe area.
        table = self.tableView
        if table.isEditing():
            table.setEditing(False, animated=False)
            # Programmatic dismissal can end editing without a delegate callback.
            if self.rowEditing and not table.isEditing():
                self.rowEditing = False
                self.updateRowSelection()

    @objc_method
    def tableView_willBeginEditingRowAtIndexPath_(self, tableView, indexPath) -> None:
        # Only a swipe on the selected row should clear its selection.
        selected = tableView.indexPathForSelectedRow
        if selected is not None and selected.isEqual(indexPath):
            tableView.deselectRowAtIndexPath(indexPath, animated=False)
        self.rowEditing = True
        self.updateRowSelection()

    @objc_method
    def tableView_didEndEditingRowAtIndexPath_(self, tableView, indexPath) -> None:
        self.rowEditing = False
        self.updateRowSelection()

    @objc_method
    def gestureRecognizer_shouldRecognizeSimultaneouslyWithGestureRecognizer_(
        self, recognizer, other
    ) -> bool:
        return True

    @objc_method
    def observeRowPan_(self, pan) -> None:
        state = pan.state
        if state == PAN_BEGAN:
            self.panActive = True
        elif state in (PAN_ENDED, PAN_CANCELLED):
            self.panActive = False
        else:
            return
        self.updateRowSelection()

    @objc_method
    def updateRowSelection(self) -> None:
        # One continuous drag can end and restart editing on reversal.
        # A new drag or edit also cancels a pending restore from the last one.
        restore = SEL("restoreRowSelection")
        NSObject.cancelPreviousPerformRequestsWithTarget_selector_object_(
            self, restore, None
        )
        if self.panActive or self.rowEditing:
            if self.tableView.allowsSelection:
                self.tableView.allowsSelection = False
            # Touchdown can highlight even a selected cell before the pan.
            # Clear the transient highlight independently of selection.
            for cell in self.tableView.visibleCells or ():
                if cell.isHighlighted():
                    cell.setHighlighted(False, animated=False)
        else:
            self.performSelector(restore, withObject=None, afterDelay=SELECTION_DELAY)

    @objc_method
    def restoreRowSelection(self) -> None:
        if not self.panActive and not self.rowEditing:
            self.tableView.allowsSelection = True


class DetailedList(_NavigationEdge, detailedlist.DetailedList):
    scroll_horizontal = True

    def create(self):
        # Toga's create() hardcodes its controller. Keep the same setup with
        # a Frost subclass so stock Toga tables retain their own delegate.
        controller = self.native_controller = FrostTableViewController.alloc().init()
        controller.interface = self.interface
        controller.impl = self
        self.native = controller.tableView
        self.native.separatorStyle = UITableViewCellSeparatorStyleNone
        self.native.delegate = controller
        self.native.allowsSelectionDuringEditing = False

        self.primary_action_enabled = False
        self.secondary_action_enabled = False
        self.detail_indicator = False
        self._color = None
        cell = UITableViewCell.alloc().initWithStyle(
            UITableViewCellStyleSubtitle, reuseIdentifier=None
        )
        self._default_title_color = cell.textLabel.textColor
        self._default_subtitle_color = cell.detailTextLabel.textColor
        self.add_constraints()

        pan = UIPanGestureRecognizer.alloc().initWithTarget(
            controller, action=SEL("observeRowPan:")
        )
        pan.delegate = controller
        # Observe both axes without cancelling or delaying UIKit's touches.
        pan.cancelsTouchesInView = False
        pan.delaysTouchesBegan = False
        pan.delaysTouchesEnded = False
        self.native.addGestureRecognizer(pan)
