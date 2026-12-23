"""Opt-in Toga widgets that scroll beneath the system navigation bar."""

import toga
from toga.platform import get_factory

__all__ = ["DetailContainer", "DetailedList", "MapView", "ScrollContainer", "WebView"]


class _PageEntry:
    def _create(self):
        # Keep the regular widget factory for everything except constructing
        # this implementation. A subclass can have any name.
        try:
            impl = getattr(get_factory("togax_frost"), self._entry_point)
        except NotImplementedError:
            return super()._create()
        return impl(interface=self)


class ScrollContainer(_PageEntry, toga.ScrollContainer):
    """A scroll container that can draw under a navigation bar."""

    _entry_point = "ScrollContainer"


class DetailContainer(_PageEntry, toga.DetailContainer):
    """Pass the navigation bar inset through to the context layout."""

    _entry_point = "DetailContainer"


class DetailedList(_PageEntry, toga.DetailedList):
    """A list whose rows can pass under the navigation bar."""

    _entry_point = "DetailedList"


class WebView(_PageEntry, toga.WebView):
    """A web view whose page can scroll under the navigation bar."""

    _entry_point = "WebView"


class MapView(_PageEntry, toga.MapView):
    """A map that extends under the navigation bar only with Liquid Glass."""

    _entry_point = "MapView"
