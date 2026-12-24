"""Read-only diagnostics for stock Toga on iOS."""

import toga


def snapshot(window, root_strip):
    scaffold = window.scaffold._impl
    page = scaffold.current_container
    if page.content is None:
        return None

    if page is scaffold.container:
        name = "root"
        scrolls = [("strip", root_strip)]
    else:
        detail = page.content.interface
        if not isinstance(detail, toga.ScrollContainer):
            return None
        name = str(page.controller.title)
        scrolls = [("detail", detail)]
        # Include visible nested strips, including those at their left limit.
        viewport = detail._impl.native.bounds
        for index, row in enumerate(detail.content.children, 1):
            if isinstance(row, toga.ScrollContainer):
                frame = row._impl.native.frame
                if (
                    frame.origin.y < viewport.origin.y + viewport.size.height
                    and frame.origin.y + frame.size.height > viewport.origin.y
                ):
                    scrolls.append((f"row {index}", row))

    lines = [f"[Insets] {name}"]
    # Read the UIWindow through Toga. Rubicon may expose UIView.window as a method.
    for label, view in (
        ("window", window._impl.native),
        ("navigation", scaffold.nav_controller.view),
        ("page", page.native),
    ):
        lines.append(f"  {label} bounds={view.bounds} safe={view.safeAreaInsets}")

    for label, widget in scrolls:
        impl = widget._impl
        view = impl.native
        doc = impl.document_container
        lines.extend(
            [
                f"  {label} frame={view.frame} safe={view.safeAreaInsets}",
                f"    raw={view.contentInset} adjusted={view.adjustedContentInset}",
                (
                    f"    offset={view.contentOffset} size={view.contentSize} "
                    f"logicalX={widget.horizontal_position} "
                    f"maxX={widget.max_horizontal_position}"
                ),
                (
                    f"    document={doc.native.frame} safe={doc.native.safeAreaInsets} "
                    f"packWidth={doc.width}"
                ),
            ]
        )
    return "\n".join(lines)
