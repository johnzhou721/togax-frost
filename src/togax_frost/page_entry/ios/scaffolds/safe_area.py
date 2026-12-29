"""Combine freshly measured page edges with UIKit's safe area."""

from toga_iOS.libs import NSLayoutConstraint, UIView
from togax_frost.libs.ios import system_version


def _track_keyboard(view):
    # Use the view bottom when dismissed, otherwise our own additional inset
    # keeps the guide open. This property requires iOS 17.
    guide = view.keyboardLayoutGuide
    guide.setUsesBottomSafeArea(False)

    # Reading layoutFrame alone doesn't trigger Toga's layoutSubviews when the
    # keyboard moves. Pin a hidden, zero-size view to the guide for that callback.
    marker = UIView.new()
    marker.hidden = True
    marker.translatesAutoresizingMaskIntoConstraints = False
    view.addSubview(marker)
    NSLayoutConstraint.activateConstraints(
        [
            marker.topAnchor.constraintEqualToAnchor(guide.topAnchor),
            marker.leftAnchor.constraintEqualToAnchor(view.leftAnchor),
            marker.widthAnchor.constraintEqualToConstant(0),
            marker.heightAnchor.constraintEqualToConstant(0),
        ]
    )
    return guide


def keyboard_overlap(page):
    """Make the docked keyboard part of the native safe area in either mode."""
    view = page.native
    if system_version() < 17 or view.window is None:
        return 0
    if not hasattr(page, "_keyboard_guide"):
        page._keyboard_guide = _track_keyboard(view)

    height = page._keyboard_guide.layoutFrame.size.height
    original = getattr(page, "_original_bottom", None)
    if not height and original is None:
        return 0

    # Preserve the app's own inset. UIKit's safe area includes our last change.
    controller = page.controller
    extra = controller.additionalSafeAreaInsets
    extra = extra() if callable(extra) else extra
    if original is None:
        original = extra.bottom
    baseline = view.safeAreaInsets.bottom - extra.bottom + original
    overlap = max(0, height - baseline)
    page._original_bottom = original if overlap else None
    if extra.bottom != original + overlap:
        extra.bottom = original + overlap
        controller.setAdditionalSafeAreaInsets(extra)
    return height if overlap else 0


def safe_edge(minimum, inset, allow_blur, relay):
    """Only a previously unoccupied edge gains new extension permissions."""
    if inset == 0 and minimum > 0:
        return minimum, True, True
    return max(inset, minimum), allow_blur, relay


def apply_safe_area(page, enabled):
    """Merge safe-area minima with the scaffold's freshly measured edges."""
    keyboard = keyboard_overlap(page)
    safe = page.native.safeAreaInsets if enabled else None
    page.top_inset, page.allow_top_blur, page.relay_top = safe_edge(
        safe.top if enabled else 0, page.top_inset, page.allow_top_blur, page.relay_top
    )
    page.bottom_inset, page.allow_bottom_blur, page.relay_bottom = safe_edge(
        max(safe.bottom, keyboard) if enabled else keyboard,
        page.bottom_inset,
        page.allow_bottom_blur,
        page.relay_bottom,
    )
    page.left_inset, page.allow_left_blur, page.relay_left = safe_edge(
        safe.left if enabled else 0,
        page.left_inset,
        page.allow_left_blur,
        page.relay_left,
    )
    page.right_inset, page.allow_right_blur, page.relay_right = safe_edge(
        safe.right if enabled else 0,
        page.right_inset,
        page.allow_right_blur,
        page.relay_right,
    )
