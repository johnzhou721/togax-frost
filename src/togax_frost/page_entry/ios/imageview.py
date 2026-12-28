"""An aspect-fill image with a blurred continuation into horizontal insets."""

from rubicon.objc import CGRectMake, ObjCClass

from toga_iOS.libs import UIViewContentMode
from toga_iOS.widgets.imageview import ImageView as TogaImageView

from .base import _NavigationEdge

SYSTEM_ULTRA_THIN_MATERIAL = 6


class ImageView(_NavigationEdge, TogaImageView):
    scroll_horizontal = True
    scroll_vertical = False
    _scroll_view = None

    def create(self):
        super().create()
        self._left = self._right = 0
        self._left_blur = self._right_blur = None

    def rehint(self):
        super().rehint()
        # Keep the artwork continuous across the sharp and blurred regions.
        self.native.contentMode = UIViewContentMode.ScaleAspectFill

    def set_image(self, image):
        super().set_image(image)
        if image is None:
            self._remove_blur()

    def _remove_blur(self):
        for view in (self._left_blur, self._right_blur):
            if view is not None:
                view.removeFromSuperview()
        self._left_blur = self._right_blur = None

    def _prepare_viewport(self, top, bottom, left, right, page):
        self._left, self._right = left, right

    def set_bounds(self, x, y, width, height):
        super().set_bounds(x, y, width, height)
        if self.interface.image is None:
            return
        # The native frame already includes both extensions. The original
        # Pack rectangle between them remains unobscured.
        self._left_blur = self._place_blur(self._left_blur, 0, self._left, height)
        self._right_blur = self._place_blur(
            self._right_blur, self._left + width, self._right, height
        )

    def _place_blur(self, view, x, width, height):
        if not width:
            if view is not None:
                view.removeFromSuperview()
            return None
        if view is None:
            effect = ObjCClass("UIBlurEffect").effectWithStyle(
                SYSTEM_ULTRA_THIN_MATERIAL
            )
            view = ObjCClass("UIVisualEffectView").alloc().initWithEffect(effect)
            view.userInteractionEnabled = False
            view.accessibilityElementsHidden = True
            self.native.addSubview(view)
        view.frame = CGRectMake(x, 0, width, height)
        return view
