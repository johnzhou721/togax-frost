"""iOS implementations for the PageEntry backend entry points."""

from . import container, scaffolds  # noqa: F401 - install hooks before widgets
from .widgets import DetailContainer, DetailedList, MapView, ScrollContainer, WebView

__all__ = ["DetailContainer", "DetailedList", "MapView", "ScrollContainer", "WebView"]
