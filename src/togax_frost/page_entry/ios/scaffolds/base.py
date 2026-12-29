"""Install PageEntry hooks for Toga's standard iOS scaffold."""

from functools import wraps

from toga_iOS.scaffolds.base import Scaffold

_init = Scaffold.__init__
_push = Scaffold.push
toga_notify_resize = Scaffold.notify_resize
_pushed_native_layout = Scaffold.pushed_native_layout


def bind_page(page):
    """Return True when a scaffold page first acquires its owner.

    A root can predate the import of Frost. A push can trigger native layout
    before the new page is returned. A detail context must never become a page.
    """
    if page.scaffold_page is None:
        page.scaffold_page = page
        return True
    assert page.scaffold_page is page
    return False


@wraps(_init)
def _init_scaffold(self, interface):
    _init(self, interface)
    bind_page(self.container)


@wraps(_push)
def _push_page(self, widget, title, on_pop):
    page = _push(self, widget, title, on_pop)
    bind_page(page)
    return page


@wraps(toga_notify_resize)
def _root_layout(self, container):
    if bind_page(container):
        # An existing Toga root may already have been laid out at this size.
        # Its detail contexts need one refresh to inherit the new owner.
        self.last_refreshed_size = None
    container.allow_top_blur = (
        not self.navigation_bar_hidden and not container.bleed_top
    )
    return toga_notify_resize(self, container)


@wraps(_pushed_native_layout)
def _pushed_layout(self, container):
    # UIKit can report safe-area changes after Toga detaches a popped page.
    if container.content is None:
        return
    bind_page(container)
    container.allow_top_blur = True
    return _pushed_native_layout(self, container)


Scaffold.__init__ = _init_scaffold
Scaffold.push = _push_page
Scaffold.notify_resize = _root_layout
Scaffold.pushed_native_layout = _pushed_layout
