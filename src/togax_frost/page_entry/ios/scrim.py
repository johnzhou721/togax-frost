"""A fixed legacy navigation backdrop. Only its mask responds to scrolling."""

from ctypes import cast
from functools import cache

from rubicon.objc import (
    CGRectMake,
    NSObject,
    ObjCClass,
    ObjCInstance,
    objc_method,
    objc_property,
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
    """Relay TogaScrollView's two delegate callbacks while a scrim is active."""

    scrim = objc_property(object, weak=True)

    @objc_method
    def scrollViewDidScroll_(self, scrollView) -> None:
        if self.scrim is not None:
            self.scrim.update_fade()
        scrollView.scrollViewDidScroll(scrollView)

    @objc_method
    def scrollViewDidChangeAdjustedContentInset_(self, scrollView) -> None:
        scrim = self.scrim
        scrollView.scrollViewDidChangeAdjustedContentInset(scrollView)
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
        if view == self.scroll_view:
            return
        if self.scroll_view is not None and self.scroll_view.delegate == self.delegate:
            self.scroll_view.delegate = self.scroll_view
        self.scroll_view = view
        if view is not None:
            view.delegate = self.delegate
        self.update_fade()

    def update_fade(self):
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
