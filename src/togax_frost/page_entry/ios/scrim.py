"""A navigation backdrop proto-widget that can track a scrollview, resize, and fade
along with it"""

from ctypes import c_bool, cast
from functools import cache

from rubicon.objc import (
    SEL,
    CGRectMake,
    NSObject,
    ObjCClass,
    ObjCInstance,
    objc_method,
    objc_property,
    send_super,
)
from rubicon.objc.runtime import objc_id

from toga_iOS.libs import UIColor, UIView

SYSTEM_ULTRA_THIN_MATERIAL = 6


def _new_scrim():
    effect = ObjCClass("UIBlurEffect").effectWithStyle(SYSTEM_ULTRA_THIN_MATERIAL)
    view = ObjCClass("UIVisualEffectView").alloc().initWithEffect(effect)
    view.userInteractionEnabled = False
    view.isAccessibilityElement = False
    # Keep the effect itself opaque. UIKit adapts both layers to appearance.
    view.contentView.backgroundColor = (
        UIColor.systemBackgroundColor().colorWithAlphaComponent(0.28)
    )
    view.layer.zPosition = 1
    return view


@cache
def _scrim_colors():
    # Sample a continuous falloff, retaining contrast behind the title.
    colors = []
    for step in range(33):
        t = step / 32
        alpha = 1.0 - (0.125 * t + 0.525 * t**2 + 0.35 * t**6)
        color = UIColor.blackColor.colorWithAlphaComponent(alpha)
        colors.append(ObjCInstance(cast(color.CGColor, objc_id)))
    return colors


class FrostScrimDelegate(NSObject):
    """Observe vertical movement and forward UIKit's delegate calls unchanged."""

    scrim = objc_property(object, weak=True)
    original = objc_property(weak=True)

    @objc_method
    def respondsToSelector_(self, selector: SEL) -> bool:
        # UIKit asks about optional callbacks when the delegate is installed.
        if send_super(
            __class__,
            self,
            "respondsToSelector:",
            selector,
            restype=c_bool,
            argtypes=[SEL],
        ):
            return True
        original = self.original
        return original is not None and original.respondsToSelector(selector)

    @objc_method
    def forwardingTargetForSelector_(self, selector: SEL):
        return self.original

    @objc_method
    def scrollViewDidScroll_(self, scrollView) -> None:
        scrim = self.scrim
        if scrim is not None:
            scrim.update_fade()
        original = self.original
        if original is not None and original.respondsToSelector(
            SEL("scrollViewDidScroll:")
        ):
            original.scrollViewDidScroll(scrollView)

    @objc_method
    def scrollViewDidChangeAdjustedContentInset_(self, scrollView) -> None:
        original = self.original
        if original is not None and original.respondsToSelector(
            SEL("scrollViewDidChangeAdjustedContentInset:")
        ):
            original.scrollViewDidChangeAdjustedContentInset(scrollView)
        scrim = self.scrim
        if scrim is not None:
            scrim.update_fade()


class NavigationScrim:
    def __init__(self, page):
        self.view = _new_scrim()
        page.native.addSubview(self.view)
        self.delegate = FrostScrimDelegate.alloc().init()
        self.delegate.scrim = self
        self.scroll_view = None
        self.opacity = None

    def resize(self, width, height):
        """Create a new mask and update appearance on resize"""
        if (self.view.bounds.size.width, self.view.bounds.size.height) == (
            width,
            height,
        ):
            return
        self.view.frame = CGRectMake(0, 0, width, height)
        self.mask = UIView.alloc().initWithFrame(self.view.bounds)
        gradient = ObjCClass("CAGradientLayer").alloc().init()
        gradient.frame = self.mask.bounds
        gradient.colors = _scrim_colors()
        self.mask.layer.addSublayer(gradient)
        self.opacity = None
        self.update_fade()

    def track(self, view):
        """Delegate swizzling for a scroll view to make it track"""
        if view == self.scroll_view:
            return
        if self.scroll_view is not None and self.scroll_view.delegate == self.delegate:
            self.scroll_view.delegate = self.delegate.original
        self.delegate.original = None
        self.scroll_view = view
        if view is not None:
            self.delegate.original = view.delegate
            view.delegate = self.delegate
        self.update_fade()

    def update_fade(self):
        """Update the fade appearance when you scroll"""
        # Some magic with the amount of scrolling to compute the desired transparency of
        # the top bar.
        view = self.scroll_view
        distance = (
            0 if view is None else view.contentOffset.y + view.adjustedContentInset.top
        )
        height = self.view.bounds.size.height
        progress = min(1.0, max(0.0, distance / height))
        opacity = 1 - progress**2 * (3 - 2 * progress)
        if opacity == self.opacity:
            return
        # UIKit copies the mask. Keep the blur itself opaque and stationary.
        self.opacity = opacity
        self.mask.alpha = opacity
        self.view.maskView = self.mask

    def remove(self):
        self.track(None)
        self.view.removeFromSuperview()
