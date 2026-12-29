from pathlib import Path

import toga
from toga.constants import COLUMN, DECORATIVE, ROW
from togax_frost import page_entry as widgets

from .page_entry import SplitScaffold

PALETTES = (
    ("Coast", ("#075985", "#0284C7", "#06B6D4", "#0D9488")),
    ("Orchard", ("#365314", "#4D7C0F", "#15803D", "#047857")),
    ("Dusk", ("#4338CA", "#7E22CE", "#A21CAF", "#BE185D")),
    ("Clay", ("#9A3412", "#C2410C", "#DC2626", "#9F1239")),
)


def header(name):
    path = Path(__file__).parent / "art" / f"{name.lower()}.jpg"
    image = toga.Image(path)
    if name == "gallery":
        # Flex along the row so the image reaches both safe edges even
        # when its intrinsic aspect ratio would give it a narrower width.
        return toga.Box(
            direction=ROW,
            height=196,
            children=[
                widgets.ImageView(image, flex=1, height=196, alt_label=DECORATIVE)
            ],
        )

    # Studies consume both axes in their own scroll view.
    return toga.ImageView(image, height=196, alt_label=DECORATIVE)


def star(widget, row, **kwargs):
    if not row.subtitle.startswith("★ "):
        row.subtitle = "★ " + row.subtitle


def unstar(widget, row, **kwargs):
    row.subtitle = row.subtitle.removeprefix("★ ")


def detailed_list(data, **style):
    return widgets.DetailedList(
        data=data,
        primary_action="Star",
        on_primary_action=star,
        secondary_action="Unstar",
        on_secondary_action=unstar,
        **style,
    )


def strip(name, colors, row):
    return toga.Box(
        direction=ROW,
        children=[
            toga.Label(
                f"   {name}  /  {row + 1:02}.{i + 1:02}",
                width=172,
                height=112,
                color="white",
                background_color=colors[(i + row) % len(colors)],
            )
            for i in range(16)
        ],
    )


def show_static_image(widget, selection, **kwargs):
    widget.detail_title = "Static image"
    scaffold = widget.scaffold

    def change_safe(switch, **kwargs):
        scaffold.safe_mode = switch.value
        for control in widget.app.safe_switches:
            if control.scaffold is scaffold:
                control.value = switch.value

    widget.detail = toga.Box(
        direction=COLUMN,
        children=[
            header("gallery"),
            toga.Switch(
                "Safe mode", value=scaffold.safe_mode, on_change=change_safe, margin=12
            ),
        ],
    )


def show_study(widget, selection, **kwargs):
    name, colors = selection
    widget.detail_title = name
    settings = widget.app.study_bleed
    widget.detail_bleed_top = settings.get(name, False)

    def toggle_study(switch, **kwargs):
        settings[name] = switch.value
        widget.detail_bleed_top = switch.value

    rows = [strip(name, colors, row) for row in range(24)]
    # Keep the control clear of the bar, even with bleed enabled.
    rows.insert(
        2,
        toga.Switch(
            "Study top bleed",
            value=widget.detail_bleed_top,
            on_change=toggle_study,
            margin_left=16,
            width=220,
            height=48,
        ),
    )
    # Both axes belong to one scroll view on the pushed page.
    widget.detail = widgets.ScrollContainer(
        content=toga.Box(direction=COLUMN, children=[header(name), *rows]),
        horizontal=True,
    )


def swatches(name, **style):
    return detailed_list(
        data=[(f"{name} {i:02}", "Swatch") for i in range(1, 41)],
        **style,
    )


def show_swatches(widget, selection, **kwargs):
    widget.detail_title = selection.title
    widget.detail = swatches(selection.title)


def collection(toggle, bar_button, gallery_bleed, safe_mode):
    # At the root a vertical scroller relays sidebar coverage to horizontal rows.
    gallery = toga.Box(direction=COLUMN, children=[header("gallery")])
    library = widgets.DetailContainer(
        context=widgets.ScrollContainer(content=gallery, horizontal=False),
        on_show_detail=show_study,
    )
    static = widgets.DetailContainer(
        detail_bleed_top=False, on_show_detail=show_static_image, height=48
    )
    static.context = toga.Button(
        "Open static image",
        on_press=lambda button, **kw: static.show_detail(None),
    )
    for row in range(12):
        name, colors = PALETTES[row % len(PALETTES)]
        gallery.add(
            widgets.ScrollContainer(
                vertical=False, height=112, content=strip(name, colors, row)
            ),
            toga.Button(
                f"Open {name} study",
                on_press=lambda button, study=(name, colors), **kw: library.show_detail(
                    study
                ),
                height=48,
            ),
        )
        if row == 0:
            gallery.add(
                static,
                toggle,
                bar_button,
                gallery_bleed,
                safe_mode,
                widgets.DetailContainer(
                    detail_bleed_top=False,
                    height=180,
                    context=detailed_list(
                        data=[(title, "View swatches") for title, _ in PALETTES],
                    ),
                    on_show_detail=show_swatches,
                ),
            )
        elif row == 1:
            gallery.add(swatches(name, height=180))
    return library


class SidebarDemo(toga.App):
    def startup(self):
        self.main_window = toga.MainWindow(title="Color studies")
        self.bar_buttons = []
        self.study_bleed = {}
        self.gallery_switches = []
        self.safe_switches = []
        self.split = SplitScaffold(
            collection(
                toga.Button("Disable sidebar", on_press=self.toggle_sidebar),
                self.bar_button(),
                self.gallery_switch(),
                self.safe_switch(),
            )
        )
        self.single = None
        self.main_window.content = self.split
        self.main_window.show()

    def safe_switch(self):
        def changed(switch, **kwargs):
            self.main_window.scaffold.safe_mode = switch.value

        switch = toga.Switch(
            "Safe mode",
            value=True,
            on_change=changed,
            margin_left=16,
            margin_right=16,
            height=44,
        )
        self.safe_switches.append(switch)
        return switch

    def gallery_switch(self):
        def changed(switch, **kwargs):
            self.main_window.scaffold.bleed_top = switch.value

        switch = toga.Switch(
            "Gallery top bleed",
            on_change=changed,
            margin_left=16,
            margin_right=16,
            height=44,
        )
        self.gallery_switches.append(switch)
        return switch

    def bar_button(self):
        button = toga.Button(self.bar_label(), on_press=self.toggle_bar)
        self.bar_buttons.append(button)
        return button

    def bar_label(self):
        if self.main_window._impl._navigation_bar_hidden:
            return "Show navigation bar"
        return "Hide navigation bar"

    def toggle_bar(self, widget, **kwargs):
        # iOS reapplies the window's root preference when swapping scaffolds.
        window = self.main_window._impl
        window._navigation_bar_hidden = not window._navigation_bar_hidden
        window.scaffold.navigation_bar_hidden = window._navigation_bar_hidden
        for button in self.bar_buttons:
            button.text = self.bar_label()

    def toggle_sidebar(self, widget, **kwargs):
        # Each navigation controller observes its own scroll views. Moving
        # one gallery between them leaves UIKit with duplicate observers.
        if self.single is None:
            self.single = widgets.Scaffold(
                collection(
                    toga.Button("Enable sidebar", on_press=self.toggle_sidebar),
                    self.bar_button(),
                    self.gallery_switch(),
                    self.safe_switch(),
                )
            )
        current = self.main_window.scaffold
        target = self.single if current is self.split else self.split
        target.safe_mode = current.safe_mode
        target.bleed_top = current.bleed_top
        self.main_window.content = target
        for switch in self.safe_switches:
            if switch.scaffold is target:
                switch.value = target.safe_mode
        for switch in self.gallery_switches:
            if switch.scaffold is target:
                switch.value = target.bleed_top


if __name__ == "__main__":
    SidebarDemo("Sidebar", "org.example.sidebar").main_loop()
