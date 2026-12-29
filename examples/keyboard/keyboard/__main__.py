"""Check a fixed footer and a full-height scroller with the keyboard open."""

import toga
from toga.constants import BOLD, COLUMN, ROW
from togax_frost import page_entry as frost


class KeyboardDemo(toga.App):
    def startup(self):
        self.main_window = toga.MainWindow(title="Keyboard")
        self.stack = frost.Scaffold()
        self.root = frost.DetailContainer(
            context=self.form(fixed=True),
            on_show_detail=self.push,
            on_hide_detail=self.sync,
        )
        self.main_window.content = self.stack
        self.stack.content = self.root
        self.main_window.show()

    def sync(self, widget, **kwargs):
        self.root_switch.value = self.stack.safe_mode

    def push(self, page, selection, **kwargs):
        page.detail_title = "Full scroll"
        page.detail = self.form(fixed=False)

    def form(self, fixed):
        def change_safe(switch, **kwargs):
            self.stack.safe_mode = switch.value

        def dismiss(widget, **kwargs):
            # Toga has no public end-editing API on iOS.
            self.main_window._impl.native.endEditing(True)

        def controls():
            switch = toga.Switch(
                "Safe mode", value=self.stack.safe_mode, on_change=change_safe
            )
            if fixed:
                self.root_switch = switch
                action = toga.Button(
                    "Full scroll ›",
                    on_press=lambda w, **kw: self.root.show_detail(True),
                )
            else:
                action = toga.Button("Dismiss", on_press=dismiss)
            return toga.Box(direction=ROW, margin=12, gap=16, children=[switch, action])

        fields = toga.Box(direction=COLUMN)
        if not fixed:
            fields.add(controls())
        for i in range(1, 31):
            fields.add(
                toga.TextInput(
                    placeholder=f"Note {i:02}",
                    on_confirm=dismiss,
                    height=44,
                    margin=(6, 16),
                )
            )

        def finish(widget, **kwargs):
            widget.text = "Reached the end"

        fields.add(toga.Button("Tap at end", height=48, on_press=finish))
        scroll = frost.ScrollContainer(content=fields, horizontal=False, flex=1)
        if not fixed:
            return scroll
        footer = toga.Box(
            direction=ROW,
            background_color="#BCEDE5",
            children=[
                toga.Label(
                    "Fixed footer", font_weight=BOLD, color="#123A40", margin=14, flex=1
                ),
                toga.Button("Dismiss", on_press=dismiss, margin=6),
            ],
        )
        return toga.Box(direction=COLUMN, children=[controls(), scroll, footer])


if __name__ == "__main__":
    KeyboardDemo("Keyboard", "org.example.keyboard").main_loop()
