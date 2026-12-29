"""Opt-in Toga widgets that scroll beneath the system navigation bar."""

import toga
from toga.platform import current_platform, get_factory
from toga.scaffolds.base import Scaffold as TogaScaffold

# Toga selects an implementation at scaffold construction, before any widgets
# necessarily exist. Register as soon as the app imports PageEntry on iOS.
if current_platform == "iOS":
    from . import ios  # noqa: F401

__all__ = [
    "DetailContainer",
    "DetailedList",
    "ImageView",
    "MapView",
    "Scaffold",
    "ScrollContainer",
    "WebView",
]


class _PageEntry:
    def _create(self):
        try:
            impl = getattr(get_factory("togax_frost"), self._entry_point)
            return impl(interface=self)
        except NotImplementedError:
            return super()._create()


class Scaffold(TogaScaffold):
    """A navigation stack whose pages can start behind the system bars."""

    def __init__(self, content=None, *, bleed_top=False, safe_mode=True):
        self._safe_mode = bool(safe_mode)
        self._bleed_top = bool(bleed_top)
        super().__init__(content)

    @property
    def safe_mode(self):
        """Reserve the system safe area on root and pushed pages."""
        return self._safe_mode

    @safe_mode.setter
    def safe_mode(self, value):
        value = bool(value)
        if value != self._safe_mode:
            self._safe_mode = value
            if hasattr(self._impl, "refresh_layout"):
                self._impl.refresh_layout()

    @property
    def bleed_top(self):
        """Default top bleed for the root and inheriting detail pages."""
        return self._bleed_top

    @bleed_top.setter
    def bleed_top(self, value):
        value = bool(value)
        if value != self._bleed_top:
            self._bleed_top = value
            if hasattr(self._impl, "refresh_layout"):
                self._impl.refresh_layout()


class ScrollContainer(_PageEntry, toga.ScrollContainer):
    """A scroll container that can draw under a navigation bar."""

    _entry_point = "ScrollContainer"


class DetailContainer(_PageEntry, toga.DetailContainer):
    """A detail container that passes its insets to nested context layouts."""

    _entry_point = "DetailContainer"

    def __init__(self, *args, detail_bleed_top=None, **kwargs):
        self._detail_bleed_top = detail_bleed_top
        super().__init__(*args, **kwargs)

    @property
    def detail_bleed_top(self):
        """Override top bleed on this detail page, or inherit with None."""
        return self._detail_bleed_top

    @detail_bleed_top.setter
    def detail_bleed_top(self, value):
        self._detail_bleed_top = value
        if hasattr(self._impl, "refresh_detail_bleed"):
            self._impl.refresh_detail_bleed()


class DetailedList(_PageEntry, toga.DetailedList):
    """A list whose rows can pass under the navigation bar."""

    _entry_point = "DetailedList"


class WebView(_PageEntry, toga.WebView):
    """A web view whose page can scroll under the navigation bar."""

    _entry_point = "WebView"


class ImageView(_PageEntry, toga.ImageView):
    """On iOS 26+, extend the image background into horizontal insets."""

    _entry_point = "ImageView"


class MapView(_PageEntry, toga.MapView):
    """A map that extends under the navigation bar only with Liquid Glass."""

    _entry_point = "MapView"
