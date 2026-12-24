"""Read-only diagnostics for stock Toga on iOS."""

from rubicon.objc import ObjCClass

import toga

device = ObjCClass("UIDevice").currentDevice
ORIENTATIONS = {
    0: "unknown",
    1: "portrait",
    2: "portraitUpsideDown",
    3: "landscapeLeft",
    4: "landscapeRight",
    5: "faceUp",
    6: "faceDown",
}


def orientation(value, *, interface=False):
    # UIKit names the interface rotation opposite to the physical device rotation.
    code = int(value)
    if interface and code in (3, 4):
        code = 7 - code
    return f"{ORIENTATIONS.get(code, 'unknown')}({value})"


def scene_snapshot(native):
    scene = native.windowScene
    if scene is None:
        return "  windowScene=detached"

    # Use the legacy readings as a comparison on iOS 26 and later.
    def geometry(label, source):
        bounds = source.coordinateSpace.bounds
        # Protocol getters can appear as methods in Rubicon.
        if callable(bounds):
            bounds = bounds()
        angle = orientation(source.interfaceOrientation, interface=True)
        return f"  {label} interface={angle} coordinateSpace={bounds}"

    lines = [
        f"  iOS={device.systemVersion} device={orientation(device.orientation)}",
        geometry("scene", scene),
    ]
    effective = getattr(scene, "effectiveGeometry", None)
    if effective is not None:
        lines.append(geometry("effectiveGeometry", effective))
    manager = scene.statusBarManager
    if manager is not None:
        lines.append(f"  statusBar={manager.statusBarFrame}")
    return "\n".join(lines)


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

    lines = [f"[Insets] {name}", scene_snapshot(window._impl.native)]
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
