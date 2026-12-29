"""Keep the image in its Pack rectangle while UIKit extends its sides."""

from rubicon.objc import ObjCClass

from toga.widgets.imageview import rehint_imageview
from toga_iOS.libs import NSLayoutConstraint, UIImageView, UIViewContentMode
from toga_iOS.widgets.imageview import ImageView as TogaImageView
from togax_frost.libs.ios import system_version

from .base import _NavigationEdge


class _LegacyImageView(TogaImageView):
    """Fill the same Pack rectangle on older systems without extending it."""

    def rehint(self):
        super().rehint()
        self.native.contentMode = UIViewContentMode.ScaleAspectFill


class _ExtendedImageView(_NavigationEdge, TogaImageView):
    scroll_horizontal = True
    scroll_vertical = False
    _scroll_view = None

    def create(self):
        wrapper = self.native = ObjCClass("UIBackgroundExtensionView").alloc().init()
        wrapper.automaticallyPlacesContentView = False
        wrapper.userInteractionEnabled = False

        image = self._image = UIImageView.alloc().init()
        image.translatesAutoresizingMaskIntoConstraints = False
        image.contentMode = UIViewContentMode.ScaleAspectFill
        image.clipsToBounds = True
        image.isAccessibilityElement = False
        wrapper.contentView = image

        # Pack already accounts for the safe area. Pin the content to the
        # full height and inset only the sides granted by _NavigationEdge.
        self._left = image.leftAnchor.constraintEqualToAnchor(wrapper.leftAnchor)
        self._right = image.rightAnchor.constraintEqualToAnchor(wrapper.rightAnchor)
        NSLayoutConstraint.activateConstraints(
            [
                self._left,
                self._right,
                image.topAnchor.constraintEqualToAnchor(wrapper.topAnchor),
                image.bottomAnchor.constraintEqualToAnchor(wrapper.bottomAnchor),
            ]
        )
        self.add_constraints()

    def _prepare_viewport(self, top, bottom, left, right, page):
        self._left.constant = left
        self._right.constant = -right

    def set_image(self, image):
        self._image.image = image._impl.native if image is not None else None

    def rehint(self):
        width, height, _ = rehint_imageview(self.interface.image, self.interface.style)
        self.interface.intrinsic.width = width
        self.interface.intrinsic.height = height


ImageView = _ExtendedImageView if system_version() >= 26 else _LegacyImageView
