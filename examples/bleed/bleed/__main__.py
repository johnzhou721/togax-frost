import toga
from toga.constants import CENTER, COLUMN, ROW
from togax_frost import page_entry

COLORS = ("#A0E8DF", "#73D4D9", "#53BCD6", "#86C3F4", "#ADC4FA")


def bands(scroll):
    content = toga.Box(direction=COLUMN)
    for index in range(30 if scroll else 5):
        band = toga.Box(
            direction=COLUMN,
            background_color=COLORS[index % len(COLORS)],
            **({"height": 88} if scroll else {"flex": 1}),
        )
        band.add(toga.Label(f"Band {index + 1:02}", text_align=CENTER, color="#082D48"))
        content.add(band)
    if scroll:

        def confirm(widget, **kwargs):
            widget.text = (
                "Tapped" if widget.text == "Tap at bottom" else "Tap at bottom"
            )

        content.add(toga.Button("Tap at bottom", on_press=confirm, height=52))
        return page_entry.ScrollContainer(content=content, horizontal=False, flex=1)
    content.style.flex = 1
    return content


class Demo(toga.App):
    def startup(self):
        self.main_window = toga.MainWindow(title="Top bleed")
        self.stack = page_entry.Scaffold(bleed_top=True)
        self.stack.content = self.page()
        self.main_window.content = self.stack
        self.main_window.show()

    def page(self, depth=0, scroll=True, fullscreen=False):
        previews = {mode: bands(mode) for mode in (True, False)}
        preview = toga.Box(direction=COLUMN, flex=1, children=[previews[scroll]])
        controls = toga.Box(direction=COLUMN, margin=12, gap=6, margin_bottom=28)
        context = toga.Box(direction=COLUMN, children=[preview, controls])
        page = page_entry.DetailContainer(context=context)

        def change_window(widget, **kwargs):
            # iOS hosts a single window. Match Window's hidden root bar.
            self.stack._impl.navigation_bar_hidden = not widget.value

        def layout_controls():
            # A full-screen viewport is the only child of the page. In
            # embedded mode the controls are a sibling outside the scroller.
            document = previews[True].content
            if scrolling.value and full.value:
                if controls.parent is not document:
                    document.insert(2, controls)
            elif controls.parent is not context:
                context.add(controls)
            full.enabled = scrolling.value

        def change_fullscreen(widget, **kwargs):
            layout_controls()

        def change_scroll(widget, **kwargs):
            preview.remove(preview.children[0])
            preview.add(previews[widget.value])
            layout_controls()

        def change_bleed(widget, **kwargs):
            self.stack.bleed_top = widget.value

        def change_safe_mode(widget, **kwargs):
            self.stack.safe_mode = widget.value

        def push(override):
            def open_page(widget, **kwargs):
                page.detail_bleed_top = override
                page.show_detail(override)

            return open_page

        def show_detail(widget, selection, **kwargs):
            mode = {None: "Inherit", True: "Bleed", False: "Inset"}[selection]
            widget.detail_title = f"{mode} · {depth + 1}"
            widget.detail = self.page(depth + 1, scrolling.value, full.value)

        page.on_show_detail = show_detail
        scrolling = toga.Switch("Scroll", value=scroll, on_change=change_scroll)
        if depth == 0:
            controls.add(
                toga.Switch(
                    "MainWindow (off = Window)", value=True, on_change=change_window
                ),
                toga.Box(
                    direction=ROW,
                    gap=12,
                    children=[
                        toga.Switch(
                            "Bleed top",
                            value=self.stack.bleed_top,
                            on_change=change_bleed,
                        ),
                        toga.Switch(
                            "Safe mode",
                            value=self.stack.safe_mode,
                            on_change=change_safe_mode,
                        ),
                    ],
                ),
            )
        full = toga.Switch("Fullscreen", value=fullscreen, on_change=change_fullscreen)
        controls.add(
            toga.Box(direction=ROW, gap=12, children=[scrolling, full]),
            toga.Label("Push a detail"),
        )
        buttons = toga.Box(direction=ROW, gap=6)
        for label, value in [("Inherit", None), ("Bleed", True), ("Inset", False)]:
            buttons.add(toga.Button(label, on_press=push(value), flex=1))
        controls.add(buttons)
        layout_controls()
        return page


if __name__ == "__main__":
    Demo("Bleed", "org.example.bleed").main_loop()
