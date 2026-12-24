from __future__ import annotations

from typing import TYPE_CHECKING

import toga
from toga.platform import get_factory
from toga.types import Size

if TYPE_CHECKING:
    from toga.images import ImageT
    from toga.types import SizeT


class RenderCanvas(toga.Canvas):
    def _create(self):
        return get_factory("togax_frost").RenderCanvas(interface=self)

    def as_image(
        self, format: type[ImageT] = toga.Image, size: SizeT | None = None
    ) -> ImageT:
        """Render the canvas as an image.

        :param format: The output type. Defaults to `toga.Image`. Pillow images and
            types provided by installed image format plugins are also supported.
        :param size: The target pixel size, or `None` for the native export size.
            A sized export scales the drawing without sending an `on_resize` event.
            Prepare any size-dependent layout before calling this method.
        :returns: The canvas as an image of the specified type.
        """
        if size is None:
            return super().as_image(format)
        size = Size(*size)
        if size.width <= 0 or size.height <= 0:
            raise ValueError("Image dimensions must be positive")
        return toga.Image(self._impl.get_image_data(size)).as_format(format)
