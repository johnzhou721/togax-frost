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
        """Render at the requested pixel size or use Toga's native export size.

        The drawing is scaled without sending an on_resize event.
        """
        if size is None:
            return super().as_image(format)
        size = Size(*size)
        if size.width <= 0 or size.height <= 0:
            raise ValueError("Image dimensions must be positive")
        return toga.Image(self._impl.get_image_data(size)).as_format(format)
