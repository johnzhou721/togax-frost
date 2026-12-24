"""Install PageEntry hooks for Toga's standard iOS scaffold."""

from functools import wraps

from toga_iOS.scaffolds import base as scaffold


class _ScaffoldContainer(scaffold.ControlledContainer):
    # Both the root and each pushed page own their own tracking controller.
    scaffold_tracked = True


# Only change the constructor used by scaffolds. Other controlled containers
# (e.g. OptionContainer tabs) do not automatically own a navigation page.
scaffold.ControlledContainer = _ScaffoldContainer


# Toga's root layout calls notify_resize after computing the status/bar inset.
# Hook it here because a window may already have bound on_native_layout.
_notify_resize = scaffold.Scaffold.notify_resize
_pushed_native_layout = scaffold.Scaffold.pushed_native_layout


@wraps(_notify_resize)
def _root_layout(self, container):
    # The root can predate the first PageEntry widget.
    container.scaffold_tracked = True
    container.allow_top_blur = not self.navigation_bar_hidden
    return _notify_resize(self, container)


@wraps(_pushed_native_layout)
def _pushed_layout(self, container):
    container.allow_top_blur = True
    return _pushed_native_layout(self, container)


scaffold.Scaffold.notify_resize = _root_layout
scaffold.Scaffold.pushed_native_layout = _pushed_layout
