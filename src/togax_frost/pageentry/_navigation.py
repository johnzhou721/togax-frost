"""Resolve the top edge of a Toga page without inspecting UIKit's subviews."""

from toga.constants import HIDDEN, NONE


def edge_widgets(root, *, simple):
    """Yield the outermost scrolling surfaces along the top of a page.

    A Box shares the page's coordinates. A context or scroll document starts
    new coordinates, so check the top of each enclosing layout separately.
    """
    if root is None:
        return

    widget = root.interface
    if widget.style.visibility == HIDDEN or widget.style.display == NONE:
        return
    if widget.layout.absolute_content_top != 0:
        return

    children = widget.children
    if children:
        # Older navigation bars need one unambiguous scroll view.
        if not simple or len(children) == 1:
            for child in children:
                yield from edge_widgets(child._impl, simple=simple)
        return

    # A detail's context stays on this page. Its detail belongs exclusively
    # to the separate page created by Scaffold.push(), even for nested details.
    context = getattr(root, "context_container", None)
    if context is not None:
        # A stock context starts below the bar. Its children cannot safely
        # extend outside it because UIKit no longer reports the covered area.
        if getattr(root, "passes_context_inset", False):
            yield root
            yield from edge_widgets(context.content, simple=simple)
        return

    # Stop at a vertical scroller. Only an opted-in horizontal viewport
    # can pass the edge through to independently scrolling columns.
    if getattr(root, "uses_top_edge", False):
        yield root
    elif not simple and getattr(root, "passes_top_edge", False):
        found = False
        for column in edge_widgets(root.document_container.content, simple=False):
            found = True
            yield column
        if found:
            # This viewport also needs to extend or it will clip the columns.
            yield root


def top_page(widget, *, simple):
    """Find the owning screen, including screens underneath a push transition."""
    scaffold = widget.interface.scaffold
    if scaffold is None or widget.container is None:
        return None

    host = scaffold._impl
    # Don't use current_container: UIKit lays out both pages during a swipe.
    for page in reversed(getattr(host, "pushed_containers", ())):
        if widget in edge_widgets(page.content, simple=simple):
            return page

    if not getattr(host, "navigation_bar_hidden", True):
        page = host.container
        if widget in edge_widgets(page.content, simple=simple):
            return page
    return None
