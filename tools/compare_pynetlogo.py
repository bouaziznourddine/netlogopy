"""Time the same NetLogo work through netlogopy and through pynetlogo.

    pip install pynetlogo
    python tools/compare_pynetlogo.py            # both libraries, a Markdown table
    python tools/compare_pynetlogo.py netlogopy  # one library, raw numbers

Each library runs in its own Python process (a process has one Java VM), on
the Wolf Sheep Predation model of the examples, headless, with the same seed.
Every line does the same NetLogo work the way the library's documentation
does it.  Times are medians, after a warm-up.
"""

import json
import os
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "Examples", "complexe", "Wolf Sheep", "Wolf Sheep Predation.nlogo")
ROWS = [
    ("start", "Start NetLogo and open the model", "s"),
    ("report", "Read one number: `count sheep`", "ms"),
    ("command", "Run one step: `go`", "ms"),
    ("slider", "Set a slider to a new value", "ms"),
    ("values", "Read a variable of 5 000 turtles", "ms"),
    ("grid_read", "Read a patch variable of the whole world (51 x 51)", "ms"),
    ("grid_write", "Write a patch variable of the whole world (51 x 51)", "ms"),
    ("record", "Set up, run 200 steps and record 2 numbers at each", "ms"),
]


def median(function, repeat, warm=5):
    for index in range(warm):
        function(-1 - index)
    samples = []
    for index in range(repeat):
        start = time.perf_counter()
        function(index)
        samples.append(time.perf_counter() - start)
    return statistics.median(samples) * 1000


def with_netlogopy():
    sys.path.insert(0, ROOT)
    from netlogopy import NetLogo
    times = {}
    start = time.perf_counter()
    nl = NetLogo(MODEL)
    times["start"] = time.perf_counter() - start
    nl.random_seed(1)
    nl.setup()
    times["report"] = median(lambda i: nl.report("count sheep"), 500, 50)
    times["command"] = median(lambda i: nl.command("go"), 100, 20)
    times["slider"] = median(lambda i: nl.globals.__setitem__("sheep-gain-from-food", 4 + (i % 50) / 100), 200)
    nl.command("create-turtles 5000 [ setxy random-xcor random-ycor ]")
    times["values"] = median(lambda i: nl.report("[xcor] of turtles"), 20)
    times["grid_read"] = median(lambda i: nl.patch_grid("pcolor", as_array=True), 20)
    grid = nl.patch_grid("pcolor", as_array=True)
    times["grid_write"] = median(lambda i: nl.set_patch_grid("pcolor", grid + (i % 3)), 10, 2)

    def record(index):
        nl.random_seed(1)
        nl.setup()
        return nl.collect(["count sheep", "count wolves"], 200)

    times["record"] = median(record, 5, 1)
    times["last"] = record(0)["count sheep"][-1]
    nl.close()
    return times


def with_pynetlogo():
    import pandas
    import pynetlogo
    sys.path.insert(0, ROOT)
    from netlogopy import _java                      # only to give both the same NetLogo and Java
    home = _java.find_netlogo_home(os.environ.get("NETLOGO_HOME"))
    times = {}
    start = time.perf_counter()
    link = pynetlogo.NetLogoLink(gui=False, netlogo_home=home, jvm_path=_java.find_jvm(home))
    link.load_model(MODEL)
    times["start"] = time.perf_counter() - start
    link.command("random-seed 1")
    link.command("setup")
    times["report"] = median(lambda i: link.report("count sheep"), 500, 50)
    times["command"] = median(lambda i: link.command("go"), 100, 20)
    times["slider"] = median(lambda i: link.command("set sheep-gain-from-food %s" % (4 + (i % 50) / 100)), 200)
    link.command("create-turtles 5000 [ setxy random-xcor random-ycor ]")
    times["values"] = median(lambda i: link.report("[xcor] of turtles"), 20)
    times["grid_read"] = median(lambda i: link.patch_report("pcolor"), 20)
    grid = link.patch_report("pcolor")
    frames = [pandas.DataFrame(grid.values + step, index=grid.index, columns=grid.columns) for step in range(3)]
    times["grid_write"] = median(lambda i: link.patch_set("pcolor", frames[i % 3]), 10, 2)

    def record(index):
        link.command("random-seed 1")
        link.command("setup")
        return link.repeat_report(["count sheep", "count wolves"], 200, go="go")

    times["record"] = median(record, 5, 1)
    times["last"] = float(list(record(0)["count sheep"])[-1])
    link.kill_workspace()
    return times


def main():
    if len(sys.argv) > 1:
        times = with_netlogopy() if sys.argv[1] == "netlogopy" else with_pynetlogo()
        print("RESULT " + json.dumps(times))
        return
    results = {}
    for library in ("netlogopy", "pynetlogo"):
        output = subprocess.run([sys.executable, os.path.abspath(__file__), library],
                                capture_output=True, text=True)
        lines = [line for line in output.stdout.splitlines() if line.startswith("RESULT ")]
        if not lines:
            sys.exit(f"{library} failed:\n{output.stdout}\n{output.stderr}")
        results[library] = json.loads(lines[-1][len("RESULT "):])
    print("sheep after the recorded run:", results["netlogopy"]["last"], results["pynetlogo"]["last"], file=sys.stderr)
    print("| Same work | netlogopy | pynetlogo |")
    print("|---|---|---|")
    for key, label, unit in ROWS:
        cells = []
        for library in ("netlogopy", "pynetlogo"):
            value = results[library][key]
            cells.append(f"{value:.1f} s" if unit == "s" else
                         (f"{value:.2f} ms" if value < 10 else f"{value:.0f} ms"))
        print(f"| {label} | {cells[0]} | {cells[1]} |")


if __name__ == "__main__":
    main()
