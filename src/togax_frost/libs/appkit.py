from ctypes import cdll, util

from rubicon.objc import CGSize, objc_const

from toga_cocoa.libs import (
    NSBitmapImageRep,
    NSImage,
    core_graphics,
)

AppKit = cdll.LoadLibrary(util.find_library("AppKit"))
NSCalibratedRGBColorSpace = objc_const(AppKit, "NSCalibratedRGBColorSpace")


__all__ = [
    "CGSize",
    "NSBitmapImageRep",
    "NSCalibratedRGBColorSpace",
    "NSImage",
    "core_graphics",
]
