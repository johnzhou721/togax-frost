"""iOS implementations for the PageEntry backend entry points."""

from . import container  # noqa: F401 - install the container hooks
from .widgets import DetailContainer, DetailedList, MapView, ScrollContainer, WebView

__all__ = ["DetailContainer", "DetailedList", "MapView", "ScrollContainer", "WebView"]
