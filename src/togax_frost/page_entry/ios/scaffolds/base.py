"""Install PageEntry hooks for Toga's standard iOS scaffold."""

from functools import wraps

from toga_iOS.scaffolds.base import Scaffold

_init = Scaffold.__init__
_push = Scaffold.push
_notify_resize = Scaffold.notify_resize
_pushed_native_layout = Scaffold.pushed_native_layout


@wraps(_init)
def _init_scaffold(self, interface):
    _init(self, interface)
    self.container.scaffold_page = self.container


@wraps(_push)
def _push_page(self, widget, title, on_pop):
    page = _push(self, widget, title, on_pop)
    page.scaffold_page = page
    return page


@wraps(_notify_resize)
def _root_layout(self, container):
    container.scaffold_page = container
    container.allow_top_blur = (
        not self.navigation_bar_hidden and not container.bleed_top
    )
    return _notify_resize(self, container)


@wraps(_pushed_native_layout)
def _pushed_layout(self, container):
    # UIKit can report safe-area changes after Toga detaches a popped page.
    if container.content is None:
        return
    container.scaffold_page = container
    container.allow_top_blur = True
    return _pushed_native_layout(self, container)


Scaffold.__init__ = _init_scaffold
Scaffold.push = _push_page
Scaffold.notify_resize = _root_layout
Scaffold.pushed_native_layout = _pushed_layout
