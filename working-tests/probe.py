import asyncio
import os
import sys
import traceback
from collections import Counter

import monitor as m
from rubicon.objc import CGPoint

import toga
from toga.scaffolds.base import Scaffold as Plain
from toga.widgets.base import Widget
from toga_iOS.container import ControlledContainer
from toga_iOS.scaffolds.base import Scaffold as Native

mode = os.environ.get("PROBE_MODE", "bleed")
quick = "quick" in mode
rotation = "rotate" in mode
raw = "plain" in mode
late = "late" in mode
refreshes = Counter()
layouts = Counter()
errors = []
original_refresh = Widget.refresh


def refresh(self):
    c = self._impl.container
    if isinstance(c, ControlledContainer) and c.content is self._impl:
        refreshes[id(c)] += 1
    return original_refresh(self)


Widget.refresh = refresh


def check(label, ok, **details):
    m.counts["checks"] += 1
    if not ok:
        errors.append((m.case, label))
        m.log("failure", label=label, **details)


def newcase(name):
    m.case = name


def observe_layout(frame, event, arg):
    # Observe native callbacks without replacing any scaffold methods.
    if event == "call" and frame.f_code.co_name in (
        "on_native_layout",
        "pushed_native_layout",
    ):
        page = frame.f_locals.get("container", frame.f_locals.get("page"))
        if isinstance(page, ControlledContainer):
            layouts[id(page)] += 1
    if (
        "sync" in mode
        and event == "return"
        and frame.f_code is Native.update_navigation_bar.__code__
    ):
        scaffold = frame.f_locals["self"]
        page = scaffold.current_container
        if (
            scaffold.pushed_containers
            and page.controller == frame.f_locals["controller"]
        ):
            m.log("force-layout", page=id(page), before=page.scaffold_page is page)
            page.native.setNeedsLayout()
            page.native.layoutIfNeeded()
            m.log("forced-layout", page=id(page), after=page.scaffold_page is page)


class LayoutProbe(toga.App):
    def startup(self):
        m.log("start", mode=mode, assertions=__debug__)
        if late:
            self.main_window = toga.MainWindow(title="Early")
            self.early = Plain(toga.Box())
            self.main_window.content = self.early
            original = self.early._impl

        methods = (
            Native.__init__,
            Native.push,
            Native.notify_resize,
            Native.notify_pushed_resize,
        )
        from togax_frost import page_entry as frost
        from togax_frost.libs.ios import supports_liquid_glass, system_version
        from togax_frost.page_entry.ios import Scaffold as Registered

        check(
            "native class untouched",
            methods
            == (
                Native.__init__,
                Native.push,
                Native.notify_resize,
                Native.notify_pushed_resize,
            ),
        )
        if late:
            check(
                "existing scaffold untouched",
                type(original) is Native and self.early._impl is original,
            )
            self.early = Plain(toga.Box())
            self.main_window.content = self.early
            check("new scaffold registered", type(self.early._impl) is Registered)
        if mode == "live-plain":
            self.main_window = toga.MainWindow(title="Existing Toga app")
            self.early = Plain(toga.Box())
            check("plain scaffold registered", type(self.early._impl) is Registered)
            self.main_window.content = self.early
            self.main_window.show()
            self.loop.create_task(self.live_import())
            return
        sys.setprofile(observe_layout)
        self.glass = supports_liquid_glass()
        m.log("platform", glass=self.glass, ios=system_version())
        if not late:
            self.main_window = toga.MainWindow(title="Layout probe")
        if mode == "safe":
            from safearea.__main__ import SafeAreaDemo, SplitScaffold

            self.stack = self.split = SplitScaffold()
            self.single = frost.Scaffold()
            for name in (
                "preview",
                "layout_button",
                "controls",
                "toggle_bar",
                "toggle_safe",
                "toggle_sidebar",
                "show_stack",
            ):
                setattr(self, name, getattr(SafeAreaDemo, name).__get__(self))
            self.layout_mode = "Static"
            self.show_stack(self.split)
        elif "split" in mode:
            from sidebar.__main__ import SidebarDemo

            self.study_bleed = {}
            self.gallery_switches = []
            self.bar_buttons = []
            self.safe_switches = []
            for name in (
                "toggle_sidebar",
                "toggle_bar",
                "gallery_switch",
                "safe_switch",
                "bar_button",
                "bar_label",
            ):
                setattr(self, name, getattr(SidebarDemo, name).__get__(self))
            from sidebar.__main__ import SplitScaffold, collection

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
        elif raw:
            from pageentry.__main__ import library

            s = self.early if late else Plain()
            s.content = library()
            self.main_window.content = s
        else:
            from bleed.__main__ import Demo

            self.stack = frost.Scaffold(bleed_top=True)
            self.page = Demo.page.__get__(self)
            self.stack.content = self.page()
            self.main_window.content = self.stack
        if mode in ("safe", "split"):
            from sidebar.page_entry import SplitScaffoldImpl

            check(
                "split scaffold registered", type(self.split._impl) is SplitScaffoldImpl
            )
        self.main_window.show()
        self.loop.create_task(self.run_cases())

    @property
    def impl(self):
        return self.main_window.scaffold._impl

    async def sample(self, tag, bleed=None, depth=None, delay=0.35, stable=True):
        newcase(tag)
        await asyncio.sleep(delay)
        s = self.impl
        if depth is not None:
            for _poll in range(100):
                coordinator = s.current_container.controller.transitionCoordinator
                if callable(coordinator):
                    coordinator = coordinator()
                if len(s.pushed_containers) == depth and coordinator is None:
                    break
                await asyncio.sleep(0.05)
            else:
                check("transition settled", False)
            if _poll:
                m.log("transition-wait", polls=_poll)
        p = s.current_container
        if depth is not None:
            check(
                "depth",
                len(s.pushed_containers) == depth,
                actual=len(s.pushed_containers),
                expected=depth,
            )
        check("page owner", p.scaffold_page is p)
        if bleed is not None:
            check(
                "bleed policy", p.bleed_top == bleed, actual=p.bleed_top, expected=bleed
            )
        if p.bleed_top:
            check(
                "bleed consumes top",
                p.top_inset == 0 and not p.allow_top_blur and not p.relay_top,
            )
        elif not raw:
            check("restored", p.top_inset == p.original_top_inset)
        shade = p.top_scrim
        check(
            "scrim",
            bool(shade)
            == (not self.glass and p.bleed_top and p.original_top_inset > 0),
        )
        if shade:
            check(
                "height of scrim", shade.view.bounds.size.height == p.original_top_inset
            )
        c = p.content
        if hasattr(c, "context_container"):
            check("context owner", c.context_container.scaffold_page is p)
        if c and hasattr(c, "document_container"):
            check("document stops owner", c.document_container.scaffold_page is None)
        start = refreshes[id(p)]
        calls = layouts[id(p)]
        if stable:
            for _ in range(3):
                p.native.setNeedsLayout()
                p.native.layoutIfNeeded()
            await asyncio.sleep(0.07)
        extra = refreshes[id(p)] - start
        if stable:
            check("steady refresh", extra == 0, extra=extra)
        m.log(
            "sample",
            page=id(p),
            depth=len(s.pushed_containers),
            owner=p.scaffold_page is p,
            bleed=p.bleed_top,
            edges=[p.top_inset, p.bottom_inset, p.left_inset, p.right_inset],
            baseline=p.original_top_inset,
            permissions=[p.allow_top_blur, p.relay_top],
            size=[p.width, p.height],
            scrim=bool(shade),
            calls=layouts[id(p)] - calls,
            extra=extra,
            refreshes=refreshes[id(p)],
        )
        return p

    async def run_cases(self):
        try:
            await asyncio.sleep(1.3)
            if "sync" in mode:
                from toga_iOS.libs import UIView

                UIView.setAnimationsEnabled(False)
            if mode == "safe":
                await self.safe_cases()
            elif raw:
                await self.plain()
            elif "split" in mode:
                await self.sidebar()
            else:
                await self.standard()
        except Exception:
            errors.append((m.case, "exception"))
            m.log("exception", trace=traceback.format_exc())
        finally:
            sys.setprofile(None)
            m.log(
                "done",
                mode=mode,
                errors=errors,
                counts=dict(m.counts),
                layouts=sum(layouts.values()),
                refreshes=sum(refreshes.values()),
            )

    async def safe_cases(self):
        for stack in [self.split, self.single]:
            name = "split" if stack is self.split else "single"
            if self.stack is not stack:
                self.show_stack(stack)
                await asyncio.sleep(0.7)
            for kind in ("Static", "V", "H", "Nested V", "Nested H"):
                self.layout_mode = kind
                newcase(name + " " + kind)
                stack.content = self.preview()
                for safe in [False, True]:
                    stack.safe_mode = safe
                    p = await self.sample(
                        name + " " + kind + " " + str(safe), False, 0, 0.32
                    )
                    check(
                        "safe bottom",
                        p.bottom_inset
                        == (p.native.safeAreaInsets.bottom if safe else 0),
                    )
                    if kind == "Static":
                        continue
                    outer = stack.content._impl
                    check("outer ownership", outer.container.scaffold_page is p)
                    doc = outer.document_container
                    check("isolated document", doc.scaffold_page is None)
                    vertical = kind.endswith("V")
                    if kind.startswith("Nested"):
                        nested = stack.content.content.children[1]._impl
                        check("child document", nested.container is doc)
                        check(
                            "child stays off navbar", nested._prev_scaffold_page is None
                        )
                        check("no navbar relay", not doc.relay_top)
                        if vertical and self.glass and p.left_inset:
                            check(
                                "nested reaches sidebar",
                                doc.relay_left and doc.left_inset == p.left_inset,
                            )
                        self.endpoint(nested, not vertical)
                    self.endpoint(outer, vertical)

    def endpoint(self, w, vertical):
        v = w.native
        inset = v.adjustedContentInset
        start = (-inset.left, -inset.top)
        end = (
            max(start[0], v.contentSize.width - v.bounds.size.width + inset.right),
            max(start[1], v.contentSize.height - v.bounds.size.height + inset.bottom),
        )
        axis = int(vertical)
        view_size = v.bounds.size.height if vertical else v.bounds.size.width
        document_size = (
            w.interface.content.layout.height
            if vertical
            else w.interface.content.layout.width
        )
        check(
            "positive scroll range if overflowing",
            document_size <= view_size or end[axis] > start[axis],
        )
        for pos in (end, start):
            v.contentOffset = CGPoint(*pos)
            actual = (v.contentOffset.x, v.contentOffset.y)
            check(
                "position reached",
                abs(actual[axis] - pos[axis]) < 1,
                expected=pos,
                actual=actual,
            )

    async def live_import(self):
        try:
            await asyncio.sleep(1.2)
            from pageentry.__main__ import library

            from togax_frost.libs.ios import supports_liquid_glass

            self.glass = supports_liquid_glass()
            root = library()
            self.early.content = root
            p = self.impl.container
            await asyncio.sleep(0.55)

            def check_context(label):
                c = root._impl.context_container
                scroll = root.context._impl
                m.log(
                    label,
                    expected_top=p.top_inset,
                    actual_top=c.top_inset,
                    owner=c.scaffold_page is p,
                    tracked=list(scroll._tracked_edges),
                )
                check("context follows owner", c.scaffold_page is p)
                check(
                    "applies nav bar", c.allow_top_blur and c.top_inset == p.top_inset
                )
                if not self.glass:
                    from togax_frost.libs.uikit import NSDirectionalRectEdgeTop

                    check(
                        "tracks top", NSDirectionalRectEdgeTop in scroll._tracked_edges
                    )

            m.log(
                "attached",
                page=p.scaffold_page is p,
                context=root._impl.context_container.scaffold_page is p,
                top=p.allow_top_blur,
            )
            await self.sample("first native callback", False, 0)
            check_context("attached-context")
            root.show_detail(root.context.data[0])
            await self.sample("first new push", False, 1, 0.9)
            old = self.impl.current_container
            self.impl.pop()
            await self.sample("return to existing root", False, 0, 0.85)
            self.detached(old)
            check_context("returned-context")
            root.refresh()
            await asyncio.sleep(0.45)
            check_context("explicit-refresh")
        except Exception:
            errors.append((m.case, "exception"))
            m.log("exception", trace=traceback.format_exc())
        finally:
            m.log(
                "done",
                mode=mode,
                errors=errors,
                counts=dict(m.counts),
                refreshes=sum(refreshes.values()),
            )

    async def plain(self):
        root = self.main_window.scaffold.content
        await self.sample("raw root", False, 0)
        for i in range(2):
            newcase("raw push " + str(i))
            root.show_detail(root.context.data[i])
            await self.sample("raw pushed " + str(i), False, 1, 0.85)
            self.impl.pop()
            await self.sample("raw back " + str(i), False, 0, 0.8)

    def detached(self, old):
        check("page released", old.content is None)
        old.last_refreshed_size = None
        try:
            old.on_native_layout(old)
        except AttributeError as exc:
            m.log("late-error", reason=str(exc))
            check("detached callback", False)
        else:
            check("detached layout ignored", old.last_refreshed_size is None)

    async def standard(self):
        root = self.stack.content
        controls = root.context.children[1].children
        scroll, full = controls[2].children
        await self.sample("embedded", True, 0)
        full.value = True
        await self.sample("fullscreen", True, 0)
        if "edges" in mode:
            await self.change_insets("root")
        root.show_detail(None)
        await self.sample("inherit", True, 1, 0.9)
        root.detail_bleed_top = False
        await self.sample("override off", False, 1)
        if "edges" in mode:
            await self.change_insets("pushed")
        old = self.impl.current_container
        self.impl.pop()
        await self.sample("root back", True, 0, 0.85)
        self.detached(old)

        if quick:
            return
        await self.scroller(root, "full top")
        controls[1].children[0].value = False
        await self.sample("root bleed off", False)
        await self.scroller(root, "normal")
        controls[1].children[1].value = False
        await self.sample("root safe off", False)
        controls[1].children[0].value = True
        await self.sample("only bleed", True)
        controls[1].children[1].value = True
        await self.sample("both on", True)
        full.value = False
        await self.sample("untrack", True)
        await self.scroller(root, "embedded again", embedded=True)
        scroll.value = False
        await self.sample("static", True)
        scroll.value = True
        full.value = True
        await self.sample("restored full", True)
        await self.scroller(root, "restored")
        controls[0].value = False
        p = await self.sample("hidden bar", None, 0, 0.8)
        from togax_frost.page_entry.ios.scaffolds.appearance import _below_status_bar

        hidden = self.glass and _below_status_bar(self.impl, p)
        check("hidden root policy", p.bleed_top == hidden)
        for override, name in [(False, "inset"), (True, "bleed"), (None, "inherited")]:
            newcase("push " + name)
            root.detail_bleed_top = override
            root.show_detail(override)
            await self.sample("hidden-root " + name, override is not False, 1, 0.9)
            detail = root.detail
            check(
                "owner detail",
                getattr(self.impl.current_container, "detail_container", None) is root,
            )
            if override is False:
                detail.detail_bleed_top = None
                detail.show_detail(None)
                await self.sample("inherit from scaffold at depth 2", True, 2, 0.85)
                self.impl.pop()
                await self.sample("back to overridden page", False, 1, 0.8)
            self.impl.pop()
            await self.sample("back to hidden " + name, hidden, 0, 0.8)
        controls[0].value = True
        await self.sample("navbar restored", True, 0, 0.8)
        self.stack.bleed_top = False
        root.detail_bleed_top = True
        root.show_detail(True)
        await self.sample("force on over off", True, 1, 0.85)
        root.detail_bleed_top = None
        await self.sample("clear override", False, 1)
        self.stack.bleed_top = True
        await self.sample("update inherited on push", True, 1)
        if rotation:
            await self.turns()
        self.impl.pop()
        await self.sample("return to enabled", True, 0, 0.85)
        await self.scroller(root, "back to root")

    async def change_insets(self, where):
        p = self.impl.current_container
        controller = p.controller
        initial = controller.additionalSafeAreaInsets
        initial = initial() if callable(initial) else initial
        cls = type(initial)
        top = p.original_top_inset
        size = (p.width, p.height)
        for top_extra, left, right in [(0, 25, 0), (0, 0, 25), (20, 0, 0), (0, 0, 0)]:
            tag = f"{where} extra {top_extra} {left} {right}"
            newcase(tag)
            before = refreshes[id(p)]
            controller.setAdditionalSafeAreaInsets(cls(top_extra, left, 0, right))
            await self.sample(tag, p.bleed_top, delay=0.38)
            check("refresh on edge change", refreshes[id(p)] > before)
            check(
                "sides applied",
                abs(p.left_inset - left) < 1 and abs(p.right_inset - right) < 1,
            )
            check(
                "width after swapping sides", abs(size[0] - p.width - left - right) < 1
            )
            check(
                "pre-bleed height",
                abs(p.original_top_inset - top - top_extra) < 1,
                actual=p.original_top_inset,
                expected=top + top_extra,
            )
            if p.bleed_top:
                check("zero while bleeding", p.top_inset == 0 and p.height == size[1])
            else:
                check("unbled top", abs(p.top_inset - top - top_extra) < 1)

    async def scroller(self, root, tag, embedded=False):
        newcase(tag)
        p = self.impl.current_container
        widget = root.context.children[0].children[0]._impl
        view = widget.native
        doc = widget.document_container
        shade = p.top_scrim
        check("document isolated", doc.scaffold_page is None)
        check("scroller owner", widget.container.scaffold_page is p)
        expected = p.bleed_top and (not embedded or self.glass)
        check("bleeding scroll", bool(widget._bleed_top) == expected, expected=expected)
        if shade:
            check("delegate tracking", (shade.scroll_view == view) == expected)
        top = view.adjustedContentInset.top
        check(
            "document top",
            abs(doc.top_inset - (-top if expected else 0)) < 1,
            top=doc.top_inset,
        )
        end = (
            view.contentSize.height
            - view.bounds.size.height
            + view.adjustedContentInset.bottom
        )
        view.contentOffset = CGPoint(0, end)
        await asyncio.sleep(0.15)
        check("end reached", end > 0 and abs(view.contentOffset.y - end) < 1)
        if shade:
            check(
                "scrim at end",
                shade.opacity == (0 if expected else 1),
                opacity=shade.opacity,
            )
        view.contentOffset = CGPoint(0, -top)
        await asyncio.sleep(0.15)
        if shade:
            check("resting scrim", shade.opacity > 0.99)
        check("origin", abs(view.contentOffset.y + view.adjustedContentInset.top) < 1)
        m.log(
            "scroll",
            bleed=expected,
            doc_top=doc.top_inset,
            adjusted=top,
            end=end,
            tracked=bool(shade and shade.scroll_view == view),
        )

    async def turns(self):
        for tag in ["left", "right", "portrait"]:

            def orientation():
                value = self.main_window._impl.native.windowScene.interfaceOrientation
                return int(value() if callable(value) else value)

            old = orientation()
            newcase(tag)
            m.log("rotate", requested=tag, before=old)
            for _ in range(100):
                await asyncio.sleep(0.15)
                if orientation() != old:
                    break
            check(
                "orientation changed", old != orientation(), old=old, new=orientation()
            )
            await self.sample("rotated " + tag, True, 1, 1.0)
            m.log("turned", after=orientation())

    async def sidebar(self):
        from sidebar.__main__ import PALETTES
        from sidebar.scaffold import PRIMARY

        from togax_frost import page_entry as frost

        for i, name in enumerate(["split", "single", "re-enabled"]):
            s = self.impl
            root = self.main_window.scaffold.content
            gallery = root.context.content
            await self.sample(name + " launch", None, 0, 0.85)
            check(
                "gallery document",
                root.context._impl.document_container.scaffold_page is None,
            )
            check("strip", gallery.children[1]._impl.container.scaffold_page is None)
            check(
                "nested detail",
                gallery.children[3]._impl.context_container.scaffold_page is None,
            )
            if i == 2:
                break
            if i == 0 and not s.nav_controller.isCollapsed():
                split = s.nav_controller
                split.hideColumn(PRIMARY)
                q = await self.sample("hide column", False, 0, 0.9)
                check(
                    "no sidebar",
                    not split.isShowingColumn(PRIMARY)
                    if self.glass
                    else split.displayMode == 1,
                )
                split.showColumn(PRIMARY)
                q = await self.sample("show column", False, 0, 0.9)
                check(
                    "sidebar shown",
                    bool(split.isShowingColumn(PRIMARY))
                    if self.glass
                    else split.displayMode in (2, 3),
                )
                if self.glass:
                    check("sidebar reserved", q.left_inset > 0 or q.right_inset > 0)
                    check(
                        "relay to gallery",
                        bool(
                            root.context._impl.document_container.relay_left
                            or root.context._impl.document_container.relay_right
                        ),
                    )
            self.main_window.scaffold.bleed_top = True
            self.main_window.scaffold.safe_mode = False
            await self.sample(name + " safe off", True)
            self.main_window.scaffold.safe_mode = True
            await self.sample(name + " safe on", True)
            if quick:
                return
            self.toggle_bar(None)
            await self.sample(name + " hidden bar", None, 0, 0.85)
            self.study_bleed["Coast"] = True
            root.show_detail(PALETTES[0])
            await self.sample(name + " pushed study", True, 1, 1)
            study = root.detail._impl
            check("study bleed", study._bleed_top)
            check(
                "study doc top",
                abs(
                    study.document_container.top_inset
                    + study.native.adjustedContentInset.top
                )
                < 1,
            )
            root.detail_bleed_top = False
            await self.sample(name + " inset study", False, 1)
            root.detail_bleed_top = True
            await self.sample(name + " study restored", True, 1)
            s.pop()
            await self.sample(name + " from study", None, 0, 1)
            self.toggle_bar(None)
            await self.sample(name + " bar shown", True, 0, 0.85)
            gallery.children[3].show_detail(None)
            await self.sample(name + " static image", False, 1, 1)
            s.pop()
            await self.sample(name + " back from static", True, 0, 0.85)
            entry = next(
                c
                for c in gallery.children
                if isinstance(c, frost.DetailContainer)
                and isinstance(c.context, frost.DetailedList)
            )
            entry.show_detail(entry.context.data[0])
            await self.sample(name + " list", False, 1, 0.95)
            s.pop()
            await self.sample(name + " back from list", True, 0, 0.85)
            self.toggle_sidebar(None)


LayoutProbe("Layout Probe", "org.example.frostlocal.LayoutProbe").main_loop()
