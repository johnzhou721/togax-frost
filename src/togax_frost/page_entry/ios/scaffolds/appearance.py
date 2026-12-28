"""Resolve top bleed for a page without changing its navigation bar appearance."""

from ctypes import cast
from functools import cache

from rubicon.objc import CGRectMake, ObjCClass, ObjCInstance
from rubicon.objc.runtime import objc_id

from toga_iOS.libs import UIColor, UIView
from togax_frost.libs.ios import supports_liquid_glass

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


def place_scrim(page):
    view = getattr(page, "top_scrim", None)
    if view is None:
        return
    owner = getattr(page, "scrim_owner", None)
    widget = owner() if owner else None
    host = page.native
    x = y = 0
    if widget is not None:
        # Anchor at the resting offset. UIKit scrolls the gradient away
        # without a delegate callback or changing the effect view's alpha.
        host = widget.native
        insets = host.adjustedContentInset
        x, y = -insets.left, -insets.top
    if view.superview != host:
        host.addSubview(view)
    width = page.native.bounds.size.width
    height = page.native.safeAreaInsets.top or page.bleed_bar_bottom
    size_changed = (view.bounds.size.width, view.bounds.size.height) != (width, height)
    if size_changed or (view.frame.origin.x, view.frame.origin.y) != (x, y):
        view.frame = CGRectMake(x, y, width, height)
    if not size_changed:
        return
    # UIKit copies an effect view's mask. Reapply it only on size changes.
    mask = UIView.alloc().initWithFrame(view.bounds)
    gradient = ObjCClass("CAGradientLayer").alloc().init()
    gradient.frame = mask.bounds
    gradient.colors = _scrim_colors()
    mask.layer.addSublayer(gradient)
    view.maskView = mask


def apply_bleed(page, requested, *, hidden_root=False):
    """Call after measuring the normal page inset, before caching layout size."""
    legacy = not supports_liquid_glass()
    enabled = bool(requested and not (legacy and hidden_root))
    bar = 0 if hidden_root else max(0, page.top_inset)
    changed = page.bleed_top != enabled or page.bleed_bar_bottom != bar
    page.bleed_top = enabled
    page.bleed_bar_bottom = bar
    if enabled:
        page.top_inset = 0
        page.allow_top_blur = False

    scrim = getattr(page, "top_scrim", None)
    if not (legacy and enabled and bar):
        if scrim is not None:
            scrim.removeFromSuperview()
            page.top_scrim = None
            page.scrim_owner = None
        return changed

    if scrim is None:
        page.top_scrim = _new_scrim()
    place_scrim(page)
    return changed
