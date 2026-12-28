"""Resolve top bleed for a page without changing its navigation bar appearance."""

from ctypes import cast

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


def _resize_scrim(view, width, height):
    if (view.bounds.size.width, view.bounds.size.height) == (width, height):
        return
    view.frame = CGRectMake(0, 0, width, height)
    # UIKit copies an effect view's mask. Reapply it only on size changes.
    mask = UIView.alloc().initWithFrame(view.bounds)
    gradient = ObjCClass("CAGradientLayer").alloc().init()
    gradient.frame = mask.bounds
    opaque = ObjCInstance(cast(UIColor.blackColor.CGColor, objc_id))
    clear = ObjCInstance(cast(UIColor.clearColor.CGColor, objc_id))
    gradient.colors = [opaque, opaque, clear]
    gradient.locations = [0.0, 0.75, 1.0]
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
        return changed

    if scrim is None:
        scrim = page.top_scrim = _new_scrim()
        page.native.addSubview(scrim)
    # Above the page content, below UIKit's own navigation material.
    _resize_scrim(
        scrim, page.native.bounds.size.width, page.native.safeAreaInsets.top or bar
    )
    return changed
