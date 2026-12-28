"""Resolve top bleed for a page without changing its navigation bar appearance."""

from ctypes import cast

from rubicon.objc import CGRectMake, ObjCClass, ObjCInstance
from rubicon.objc.runtime import objc_id

from toga_iOS.libs import UIColor, UIView
from togax_frost.libs.ios import supports_liquid_glass

FADE = 48


def _new_scrim():
    view = UIView.alloc().init()
    view.userInteractionEnabled = False
    view.isAccessibilityElement = False
    # UIKit re-resolves the dynamic color when the page changes appearance.
    view.backgroundColor = UIColor.systemBackgroundColor()
    view.alpha = 0.65
    mask = ObjCClass("CAGradientLayer").alloc().init()
    opaque = ObjCInstance(cast(UIColor.blackColor.CGColor, objc_id))
    clear = ObjCInstance(cast(UIColor.clearColor.CGColor, objc_id))
    mask.colors = [opaque, opaque, clear]
    view.layer.mask = mask
    return view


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
    scrim.layer.zPosition = 1
    height = bar + FADE
    scrim.frame = CGRectMake(0, 0, page.native.bounds.size.width, height)
    mask = scrim.layer.mask
    # Avoid an implicit Core Animation transition on each layout pass.
    transaction = ObjCClass("CATransaction")
    transaction.begin()
    try:
        transaction.setDisableActions(True)
        mask.frame = scrim.bounds
        mask.locations = [0.0, bar / height, 1.0]
    finally:
        transaction.commit()
    return changed
