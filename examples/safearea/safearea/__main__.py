"""A single screen for comparing the five safe-area layouts."""

from sidebar.page_entry import SplitScaffold

import toga
from toga.constants import CENTER, COLUMN, ROW
from togax_frost import Scaffold, ScrollContainer

COLORS = ("#145A72", "#08796C", "#624397", "#A04245")


def strip(vertical, *, lane=None):
    """Number both ends so clipping and extra scroll travel are visible."""
    content = toga.Box(direction=COLUMN if vertical else ROW)
    for index in range(1, 17):
        label = f"{index:02}" if lane is None else f"{lane:02} / {index:02}"
        content.add(
            toga.Label(
                label,
                color="white",
                background_color=COLORS[(index - 1) % 4],
                text_align=CENTER,
                **({"height": 100} if vertical else {"width": 160}),
            )
        )
    return content


class SafeAreaDemo(toga.App):
    def startup(self):
        self.main_window = toga.MainWindow(title="Safe area")
        self.layout_mode = "Static"
        self.split = SplitScaffold()
        self.single = Scaffold()
        self.show_stack(self.split)
        self.main_window.show()

    def show_stack(self, stack):
        # Give each controller its own scroll views and keep the current layout.
        self.stack = stack
        stack.content = self.preview()
        self.main_window.content = stack

    def toggle_sidebar(self, switch, **kwargs):
        target = self.split if switch.value else self.single
        target.safe_mode = self.stack.safe_mode
        self.show_stack(target)

    def toggle_bar(self, switch, **kwargs):
        window = self.main_window._impl
        # Preserve the root preference when switching navigation controllers.
        window._navigation_bar_hidden = not switch.value
        window.scaffold.navigation_bar_hidden = not switch.value

    def toggle_safe(self, switch, **kwargs):
        self.stack.safe_mode = switch.value

    def layout_button(self, title):
        def select(widget, **kwargs):
            self.layout_mode = title
            self.stack.content = self.preview()

        return toga.Button(
            title, on_press=select, flex=1, enabled=title != self.layout_mode
        )

    def controls(self):
        panel = toga.Box(direction=COLUMN, gap=4, margin=8)
        panel.add(
            toga.Switch(
                "Sidebar", value=self.stack is self.split, on_change=self.toggle_sidebar
            ),
            toga.Switch(
                "Navigation bar",
                value=not self.main_window._impl._navigation_bar_hidden,
                on_change=self.toggle_bar,
            ),
            toga.Switch(
                "Safe mode", value=self.stack.safe_mode, on_change=self.toggle_safe
            ),
        )
        for row in (("Static", "V", "H"), ("Nested V", "Nested H")):
            panel.add(
                toga.Box(
                    direction=ROW, children=[self.layout_button(name) for name in row]
                )
            )
        return panel

    def preview(self):
        if self.layout_mode == "Static":
            # Mark all four Pack edges without UIKit scroll adjustment.
            middle = toga.Box(direction=ROW, flex=1)
            panel = self.controls()
            panel.style.flex = 1
            middle.add(
                toga.Box(width=5, background_color=COLORS[0]),
                panel,
                toga.Box(width=5, background_color=COLORS[0]),
            )
            return toga.Box(
                direction=COLUMN,
                children=[
                    toga.Box(height=5, background_color=COLORS[0]),
                    middle,
                    toga.Box(height=5, background_color=COLORS[0]),
                ],
            )

        vertical = self.layout_mode in ("V", "Nested V")
        if self.layout_mode in ("Nested V", "Nested H"):
            content = toga.Box(direction=COLUMN if vertical else ROW)
            for lane in range(1, 9):
                content.add(
                    ScrollContainer(
                        content=strip(not vertical, lane=lane),
                        vertical=not vertical,
                        horizontal=vertical,
                        **({"height": 150} if vertical else {"width": 220}),
                    )
                )
        else:
            content = strip(vertical)
        # The panel travels with the outer document. No fixed chrome
        # intercepts a viewport edge or changes legacy bar eligibility.
        panel = self.controls()
        if not vertical:
            panel.style.width = 250
        content.insert(0, panel)
        return ScrollContainer(
            content=content, vertical=vertical, horizontal=not vertical
        )


if __name__ == "__main__":
    SafeAreaDemo("Safe Area", "org.example.safearea").main_loop()
