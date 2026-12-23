"""Resolve the edges of a Toga page without inspecting UIKit's subviews."""

from enum import Enum, auto

from toga.constants import HIDDEN, NONE


class Edge(Enum):
    TITLE_BAR = auto()
    LEFT_SIDEBAR = auto()

    @property
    def allows_cross_axis_extension(self):
        """Only a sidebar can let a viewport relay its edge to a nested scroller."""
        return self is Edge.LEFT_SIDEBAR


def edge_widgets(root, *, simple, edge=Edge.TITLE_BAR):
    """Yield the outermost scrolling surfaces along a page edge.

    A Box shares the page's coordinates. A detail context starts
    new coordinates, so check the edge of each enclosing layout separately.
    """
    if root is None:
        return

    widget = root.interface
    if widget.style.visibility == HIDDEN or widget.style.display == NONE:
        return
    at_top = edge is Edge.TITLE_BAR
    layout = widget.layout
    offset = layout.absolute_content_top if at_top else layout.absolute_content_left
    if offset != 0:
        return

    children = widget.children
    if children:
        # Older navigation bars need one unambiguous scroll view.
        if not simple or len(children) == 1:
            for child in children:
                yield from edge_widgets(child._impl, simple=simple, edge=edge)
        return

    # A detail's context stays on this page. Its detail belongs exclusively
    # to the separate page created by Scaffold.push(), even for nested details.
    context = getattr(root, "context_container", None)
    if context is not None:
        # A stock context starts below the bar. Its children cannot safely
        # extend outside it because UIKit no longer reports the covered area.
        if getattr(root, "passes_context_inset", False):
            targets = edge_widgets(context.content, simple=simple, edge=edge)
            if at_top:
                # Context layout can precede layout of its children.
                yield root
            yield from targets
        return

    # A scroller owns its axis. Only a sidebar may cross a perpendicular
    # viewport, and only if a nested scroller actually reaches that edge.
    if getattr(root, "uses_top_edge" if at_top else "uses_side_edge", False):
        yield root
    elif edge.allows_cross_axis_extension and getattr(root, "uses_top_edge", False):
        document = getattr(root, "document_container", None)
        if document is not None:
            targets = list(edge_widgets(document.content, simple=simple, edge=edge))
            if targets:
                yield root
                yield from targets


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
