"""UIKit bindings and constants used by Frost."""

from rubicon.objc import ObjCClass

from toga_iOS.libs import NSBundle

UIDevice = ObjCClass("UIDevice")

NSDirectionalRectEdgeTop = 1
NSDirectionalRectEdgeLeading = 2
NSDirectionalRectEdgeBottom = 4
NSDirectionalRectEdgeTrailing = 8
UIUserInterfaceIdiomPad = 1
UIUserInterfaceLayoutDirectionRightToLeft = 1

__all__ = [
    "NSBundle",
    "NSDirectionalRectEdgeBottom",
    "NSDirectionalRectEdgeLeading",
    "NSDirectionalRectEdgeTop",
    "NSDirectionalRectEdgeTrailing",
    "UIDevice",
    "UIUserInterfaceIdiomPad",
    "UIUserInterfaceLayoutDirectionRightToLeft",
]
