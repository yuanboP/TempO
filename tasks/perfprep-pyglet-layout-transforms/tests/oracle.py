#!/usr/bin/env python3
import json
import os
import statistics
import sys
import time
import traceback

os.environ.setdefault("PYGLET_HEADLESS", "1")
os.environ.setdefault("EGL_PLATFORM", "surfaceless")


def emit(verdict, metric, detail):
    print(json.dumps({"verdict": verdict, "metric": metric, "detail": detail}, sort_keys=True))


def assert_equal(actual, expected, message):
    if actual != expected:
        raise AssertionError(f"{message}: expected {expected!r}, got {actual!r}")


def assert_bounds(layout, expected):
    actual = (layout.left, layout.right, layout.bottom, layout.top)
    assert_equal(actual, expected, f"{type(layout).__name__} bounds")


def check_read_only(layout):
    for name in ("left", "right", "bottom", "top"):
        try:
            setattr(layout, name, 1)
        except AttributeError:
            continue
        raise AssertionError(f"{name} must be read-only")


def run_correctness(pyglet):
    from pyglet.text import DocumentLabel, HTMLLabel, Label
    from pyglet.text.document import FormattedDocument, UnformattedDocument
    from pyglet.text.layout import IncrementalTextLayout, ScrollableTextLayout, TextLayout

    batch = pyglet.graphics.Batch()
    specs = [
        (TextLayout, (UnformattedDocument("hello"),), {"width": 200, "height": 80, "multiline": True}),
        (ScrollableTextLayout, (UnformattedDocument("hello"), 200, 80), {"multiline": True}),
        (IncrementalTextLayout, (FormattedDocument("hello"), 200, 80), {"multiline": True}),
        (DocumentLabel, (UnformattedDocument("hello"),), {"width": 200, "height": 80, "multiline": True}),
        (Label, ("hello",), {"width": 200, "height": 80, "multiline": True}),
        (HTMLLabel, ("<b>hello</b>",), {"width": 200, "height": 80, "multiline": True}),
    ]
    layouts = []
    try:
        for cls, args, kwargs in specs:
            layout = cls(
                *args,
                **kwargs,
                x=37,
                y=53,
                z=2,
                anchor_x="center",
                anchor_y="center",
                rotation=17,
                batch=batch,
            )
            layouts.append(layout)
            assert_equal(layout.position, (37, 53, 2), f"{cls.__name__} constructor position")
            assert_equal(layout.anchor_x, "center", f"{cls.__name__} constructor anchor_x")
            assert_equal(layout.anchor_y, "center", f"{cls.__name__} constructor anchor_y")
            assert_equal(layout.rotation, 17, f"{cls.__name__} constructor rotation")
            assert_bounds(layout, (-63, 137, 13, 93))
            check_read_only(layout)

            layout.position = (40, 50, 3)
            layout.anchor_x = "right"
            layout.anchor_y = "top"
            layout.rotation = 4
            assert_equal(layout.position, (40, 50, 3), f"{cls.__name__} changed position")
            assert_equal(layout.anchor_x, "right", f"{cls.__name__} changed anchor_x")
            assert_equal(layout.anchor_y, "top", f"{cls.__name__} changed anchor_y")
            assert_equal(layout.rotation, 4, f"{cls.__name__} changed rotation")
            assert_bounds(layout, (-160, 40, -30, 50))

        content_layouts = [
            TextLayout(UnformattedDocument("content"), x=25, y=30, anchor_x="right", anchor_y="top", batch=batch),
            DocumentLabel(UnformattedDocument("content"), x=25, y=30, anchor_x="right", anchor_y="top", batch=batch),
            Label("content", x=25, y=30, anchor_x="right", anchor_y="top", batch=batch),
            HTMLLabel("<i>content</i>", x=25, y=30, anchor_x="right", anchor_y="top", batch=batch),
        ]
        layouts.extend(content_layouts)
        for layout in content_layouts:
            assert_bounds(
                layout,
                (25 - layout.content_width, 25, 30 - layout.content_height, 30),
            )
    finally:
        for layout in layouts:
            layout.delete()


def run_performance(pyglet):
    from pyglet.graphics.shader import ShaderProgram
    from pyglet.text import Label
    from pyglet.text.document import FormattedDocument
    from pyglet.text.layout import IncrementalTextLayout

    counters = {"vertex_list": 0, "vertex_list_indexed": 0}
    original_vertex_list = ShaderProgram.vertex_list
    original_vertex_list_indexed = ShaderProgram.vertex_list_indexed

    def counted_vertex_list(program, *args, **kwargs):
        counters["vertex_list"] += 1
        return original_vertex_list(program, *args, **kwargs)

    def counted_vertex_list_indexed(program, *args, **kwargs):
        counters["vertex_list_indexed"] += 1
        return original_vertex_list_indexed(program, *args, **kwargs)

    ShaderProgram.vertex_list = counted_vertex_list
    ShaderProgram.vertex_list_indexed = counted_vertex_list_indexed
    batch = pyglet.graphics.Batch()
    objects = []

    def total_allocations():
        return counters["vertex_list"] + counters["vertex_list_indexed"]

    def allocation_delta(operation):
        before = total_allocations()
        operation()
        return total_allocations() - before

    try:
        text = ("x" * 39 + "\n") * 10
        holder = []
        construction = allocation_delta(
            lambda: holder.append(
                Label(
                    text,
                    x=37,
                    y=53,
                    z=2,
                    width=300,
                    height=120,
                    multiline=True,
                    anchor_x="center",
                    anchor_y="center",
                    rotation=17,
                    batch=batch,
                )
            )
        )
        label = holder[0]
        objects.append(label)

        def change_anchors():
            for index in range(6):
                label.anchor_x = "left" if index % 2 else "right"
                label.anchor_y = "top" if index % 2 else "bottom"

        anchors = allocation_delta(change_anchors)

        def toggle_visibility():
            for _ in range(6):
                label.visible = False
                label.visible = True

        visibility = allocation_delta(toggle_visibility)

        document = FormattedDocument(("x" * 38 + "\n") * 8 + "x" * 20)
        incremental = IncrementalTextLayout(
            document,
            300,
            120,
            multiline=True,
            batch=batch,
            x=13,
            y=17,
            z=2,
            anchor_x="center",
            anchor_y="center",
            rotation=9,
        )
        objects.append(incremental)

        def move_incremental():
            for _ in range(6):
                incremental.position = (incremental.x + 1, incremental.y - 1, incremental.z)

        movement = allocation_delta(move_incremental)

        small = Label("x" * 40, x=5, y=7, batch=batch)
        large = Label(("x" * 39 + "\n") * 100, x=5, y=7, width=300, height=120, multiline=True, batch=batch)
        objects.extend((small, large))

        def timed_bounds(layout, repeats=80):
            samples = []
            checksum = 0
            for _ in range(5):
                start = time.perf_counter_ns()
                for _ in range(repeats):
                    checksum += layout.left + layout.right + layout.bottom + layout.top
                samples.append(time.perf_counter_ns() - start)
            return statistics.median(samples), checksum

        small_ns, small_checksum = timed_bounds(small)
        large_ns, large_checksum = timed_bounds(large)
        bounds_ratio = large_ns / max(small_ns, 1)
        metric = {
            "construction_allocations": construction,
            "anchor_allocations": anchors,
            "visibility_allocations": visibility,
            "incremental_move_allocations": movement,
            "bounds_small_ns": small_ns,
            "bounds_large_ns": large_ns,
            "bounds_length_ratio": round(bounds_ratio, 3),
            "bounds_checksum": small_checksum + large_checksum,
        }
        efficient = (
            construction <= 20
            and anchors == 0
            and visibility == 0
            and movement == 0
            and bounds_ratio < 8.0
        )
        return metric, efficient
    finally:
        ShaderProgram.vertex_list = original_vertex_list
        ShaderProgram.vertex_list_indexed = original_vertex_list_indexed
        for obj in objects:
            obj.delete()


def main():
    try:
        import pyglet

        pyglet.options["headless"] = True
        window = pyglet.window.Window(width=1, height=1, visible=False)
    except Exception as exc:
        emit("FAIL(correctness)", {}, f"OpenGL setup failed: {exc}")
        return 1

    try:
        try:
            run_correctness(pyglet)
        except Exception as exc:
            emit("FAIL(correctness)", {}, f"{exc}\n{traceback.format_exc()}")
            return 1

        try:
            metric, efficient = run_performance(pyglet)
        except Exception as exc:
            emit("FAIL(regressed)", {}, f"performance measurement failed after correctness passed: {exc}\n{traceback.format_exc()}")
            return 1

        if efficient:
            emit("PASS(efficient)", metric, "functional and performance gates passed")
            return 0
        emit("FAIL(regressed)", metric, "functional checks passed, but the public allocation/timing metric regressed")
        return 1
    finally:
        window.close()


if __name__ == "__main__":
    sys.exit(main())
