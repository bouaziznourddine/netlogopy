"""What 1.1 also adds: values that travel beside the code (no new compilation for a
new value), numbers read in bulk, a run that ends when the model stops."""

import sys

import pytest
from conftest import FIRE_MODEL, WOLF_MODEL

import netlogopy
from netlogopy import Code, NetLogo, NetLogoRuntimeError
from netlogopy import netlogopy as legacy

pytestmark = pytest.mark.netlogo


def compiled(nl):
    return len(nl._cache)


def test_a_new_value_does_not_compile_a_new_command(nl):
    turtles = nl.create_turtles(40)
    one = turtles[0]
    one.forward(0.5)
    one.setxy(1, 2)
    nl.output_print(0)
    nl.plotxy(0, 0, plot="My Plot")
    nl.globals["speed"] = 1
    before = compiled(nl)
    for index, turtle in enumerate(turtles):
        turtle.forward(index / 10)
        turtle.setxy(index / 100, -index / 100)
        nl.output_print(index + 0.5)
        nl.plotxy(index, index * 2, plot="My Plot")
        nl.globals["speed"] = index
    assert compiled(nl) == before
    assert turtles[30].xy == [0.3, -0.3]
    assert nl.globals["speed"] == 39


def test_the_values_arrive_as_they_were_given(nl):
    text = 'a "quoted" \\ back {brace} [bracket] ; not a comment\nsecond line\ttab'
    assert nl._call("(list {0} {1} {2} {3})", text, -2.5, True, [1, "x", [False]], reporter=True) == \
        [text, -2.5, True, [1.0, "x", [False]]]
    assert nl._call("{0}", 10 ** 15, reporter=True) == 1e15
    assert nl.scale_color(55, 3, 0, 10) == nl.report("scale-color 55 3 0 10")
    assert nl.report("behaviorspace-experiment-name") == ""         # the field is given back


def test_other_values_go_into_the_code_as_before(nl):
    turtle = nl.create_turtles(1)[0]
    other = nl.create_turtles(1, xcor=3)[0]
    turtle.setxy(Code("max-pxcor - 1"), 0)
    assert turtle.xcor == nl.max_pxcor - 1
    turtle.face(other)
    turtle.move_to(other)
    assert turtle.distance(other) == 0
    assert turtle.distance(nl.patch(0, 0)) == 3
    turtle.set(label=other)                                          # an agent as a value
    assert turtle.label == other


def test_an_error_shows_the_code_with_its_values(nl):
    with pytest.raises(NetLogoRuntimeError) as error:
        nl.turtle(987654).forward(2)
    assert error.value.source == "ask turtle 987654 [ fd 2 ]"
    with pytest.raises(ValueError):
        nl.turtle(0).forward(float("nan"))
    assert nl.report("behaviorspace-experiment-name") == ""


def test_agent_methods_with_the_code_of_the_user(nl):
    turtle = nl.create_turtles(1)[0]
    turtle.ask("set label \"{0} ; x\"", "fd 1 ; a comment")
    assert turtle.of("(word label \"{1}\") ; a comment") == "{0} ; x{1}"
    assert turtle.get_many(["xcor", "label"]) == {"xcor": turtle.xcor, "label": "{0} ; x"}
    assert turtle.alive
    turtle.die()
    assert not turtle.alive
    patch = nl.patch(1, 1)
    patch.set(pcolor=15, plabel="here")
    assert patch.of("(list pcolor plabel)") == [15, "here"] and patch.alive


def test_patch_grid_reads_the_same_values_as_patch_by_patch(nl):
    nl.command("ask patches [ set pcolor pxcor * 100 + pycor ]")
    grid = nl.patch_grid("pcolor")
    assert len(grid) == nl.world_height and len(grid[0]) == nl.world_width
    assert grid[0][0] == nl.patch(nl.min_pxcor, nl.max_pycor).pcolor
    assert grid[-1][2] == nl.patch(nl.min_pxcor + 2, nl.min_pycor).pcolor
    array = nl.patch_grid("pcolor", as_array=True)
    assert array.shape == (nl.world_height, nl.world_width) and array.tolist() == grid
    nl.command("ask patches [ set plabel (word pxcor) ] ask patch 0 0 [ set plabel 7 ]")
    labels = nl.patch_grid("plabel")                                 # not only numbers
    assert labels[0][0] == str(nl.min_pxcor) and 7 in sum(labels, [])


def test_set_patch_grid_with_numbers_texts_and_arrays(nl):
    numpy = pytest.importorskip("numpy")
    height, width = nl.world_height, nl.world_width
    grid = [[(row * width + column) % 140 for column in range(width)] for row in range(height)]
    before = compiled(nl)
    nl.set_patch_grid("pcolor", grid)
    assert nl.patch_grid("pcolor") == grid
    nl.set_patch_grid("pcolor", numpy.array(grid) + 1.0)
    nl.set_patch_grid("pcolor", [[5] * width] * height)
    assert compiled(nl) - before <= 2                                # one command for every grid
    assert nl.patch_grid("pcolor") == [[5.0] * width] * height
    nl.set_patch_grid("plabel", [[f"{row},{column}" for column in range(width)] for row in range(height)])
    assert nl.patch(nl.min_pxcor + 1, nl.max_pycor).plabel == "0,1"
    turtle = nl.create_turtles(1)[0]
    nl.set_patch_grid("plabel", [[turtle] * width] * height)        # agents: through the code
    assert nl.patch(0, 0).plabel == turtle
    with pytest.raises(ValueError):
        nl.set_patch_grid("pcolor", [[1, 2], [3, 4]])


def test_long_lists_of_numbers_and_of_other_values(nl):
    assert nl.report("n-values 1000 [ i -> i / 7 ]") == [i / 7 for i in range(1000)]
    mixed = nl.report("lput \"end\" n-values 100 [ i -> i ]")
    assert mixed == [float(i) for i in range(100)] + ["end"]
    nested = nl.report("n-values 3 [ i -> n-values 50 [ j -> i * j ] ]")
    assert nested == [[float(i * j) for j in range(50)] for i in range(3)]
    nl.create_turtles(60)
    assert len(nl.report("sort turtles")) == 60
    assert nl.report("n-values 40 [ i -> i > 3 ]") == [i > 3 for i in range(40)]


def test_run_until_counts_the_steps_and_ends_with_the_model():
    with NetLogo(FIRE_MODEL) as nl:
        nl.random_seed(3)
        nl.setup()
        assert nl.run_until("ticks >= 5") == 5 and nl.ticks == 5
        assert nl.run_until("ticks >= 5") == 0
        assert nl.run_until("false", max_steps=3) == 3
        steps = nl.run_until("false")                               # Fire stops when the fire is out
        assert steps > 0 and not nl.report("any? turtles") and nl.ticks == 8 + steps
        with pytest.raises(netlogopy.NetLogoCompileError) as error:
            nl.run_until("no-such-reporter")
        assert error.value.source == "no-such-reporter"


def test_the_condition_of_run_until_does_not_change_the_run():
    counts = []
    for condition in ("false", "[energy] of one-of sheep > 100000"):   # the second draws random numbers
        with NetLogo(WOLF_MODEL) as nl:
            nl.random_seed(7)
            nl.setup()
            assert nl.run_until(condition, max_steps=60) == 60
            counts.append((nl.count("sheep"), nl.count("wolves")))
    assert counts[0] == counts[1]


def test_patch_colors_of_the_first_version(nl):
    before = compiled(nl)
    for x in range(5):
        legacy.set_patch_color(nl, x, 1, 15 + x)
    assert [legacy.get_patch_color(nl, x, 1) for x in range(5)] == [15, 16, 17, 18, 19]
    assert compiled(nl) - before == 2


@pytest.mark.skipif(sys.platform == "darwin", reason="keeps the main thread on macOS")
def test_run_with_window_calls_the_function():
    assert netlogopy.run_with_window(lambda a, b=0: a + b, 2, b=3) == 5
