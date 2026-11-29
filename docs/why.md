# Why netlogopy

netlogopy runs NetLogo inside Python, headless or in the NetLogo window, with
agents as Python objects. This page shows what that gives, how fast a call
is, and how it compares with [pynetlogo](https://github.com/quaquel/pyNetLogo)
(formerly pyNetLogo), the other maintained library, as its own documentation
describes it (checked in November 2026). For the other libraries (NL4Py,
nlrx, Mesa, AgentPy, SimPy, Agents.jl...), see
[Comparison with other libraries](comparison.md).

## At a glance

| | netlogopy 1.1 | pynetlogo 0.5.2 |
|---|---|---|
| Install | `pip install netlogopy` | `pip install pynetlogo` |
| Depends on | JPype | JPype, NumPy, SciPy, pandas |
| NetLogo versions | 6.x and 7.x, both tested at each change | 6.1 and newer; its documentation names 6.3, and its author and users report that it works with NetLogo 7 ([issue 90](https://github.com/quaquel/pyNetLogo/issues/90)) |
| Java | NetLogo's own runtime from NetLogo 6.3; Java 11+ for older NetLogo | the JVM found by JPype (`jvm_path` to choose one) |
| How NetLogo runs | JVM inside the Python process (JPype), NetLogo's own classes | JVM inside the Python process (JPype), through a Java bridge (`netlogolink.jar`) |
| NetLogo window | yes (Windows, Linux; macOS through `run_with_window`, not tested) | yes, `gui=True` (not macOS) |
| Several models at once | any number of headless sessions, in threads; `run_experiment(workers=...)` | no built-in API; its examples run in parallel with ipyparallel or multiprocessing |
| Agent classes | `Turtle`, `Patch`, `Link` objects | none (NetLogo code) |
| Background runs | `start`, `pause`, `resume`, `stop` | no |
| Interface widgets from Python | add buttons, sliders, plots..., press buttons | no |
| Results | Python values (lists, agents), tables of agents, pandas and NumPy optional | Python values, NumPy arrays, pandas DataFrames |
| Reading without changing the run | yes: recorded reporters use NetLogo's auxiliary random generator | not documented |
| BehaviorSpace experiments of the model | read from the file and run in parallel: `run_behaviorspace` | no |
| Designs, sensitivity, calibration | `latin_hypercube`, `sensitivity` (SALib), `calibrate` | examples with SALib, written by the user |
| Reinforcement learning | Gymnasium environment: `netlogopy.rl.NetLogoEnv` | no |
| Jupyter | a session displays its view; `view_array`, `record_gif` | no |
| License | MIT | BSD-3-Clause |
| Latest release | 1.1.0 | 0.5.2 (February 2024) |

## How NetLogo is run

netlogopy starts a Java virtual machine inside the Python process with
[JPype](https://jpype.readthedocs.io) and calls NetLogo's own classes
(`HeadlessWorkspace`, and `App` for the window): a call to NetLogo is a Java
method call, with no server and no port. See [How it works](how-it-works.md).

## Speed of a call

Measured with [`tools/benchmark.py`](https://github.com/bouaziznourddine/netlogopy/blob/main/tools/benchmark.py)
(headless, bundled model with 100 turtles, median of 2000 calls after a
warm-up, Windows 11, Python 3.13):

| Repeated call | NetLogo 7.0.0 | NetLogo 6.2.2 |
|---|---|---|
| `nl.command("tick")` | 0.04 ms | 0.04 ms |
| `nl.report("count turtles")` | 0.03 ms | 0.02 ms |
| `turtle.xcor` | 0.02 ms | 0.03 ms |
| `nl.command("ask turtles [ fd 1 ]")` | 0.18 ms | 0.17 ms |
| `nl.report([...])`, 3 reporters at once | 0.03 ms | 0.12 ms |

Two things make this fast: the call stays in the process, and netlogopy keeps
the compiled code, so a command or reporter is compiled by NetLogo once and
then only runs. A Python loop can therefore drive the simulation step by
step (decide, move agents, read values) without slowing it down.

Run `python tools/benchmark.py` to measure on your own machine.

## Speed compared with pynetlogo

pynetlogo publishes no time per call, so we measured both with
[`tools/compare_pynetlogo.py`](https://github.com/bouaziznourddine/netlogopy/blob/main/tools/compare_pynetlogo.py):
the same NetLogo work, written for each library as its documentation shows,
on Wolf Sheep Predation, headless, each library in its own process (medians
after a warm-up; pynetlogo 0.5.2, Windows 11, Python 3.13, November 2026).

| Same work, NetLogo 7.0.0 | netlogopy | pynetlogo |
|---|---|---|
| Start NetLogo and open the model | 9.0 s | 8.6 s |
| Read one number: `count sheep` | 0.15 ms | 13 ms |
| Run one step: `go` | 3.5 ms | 11 ms |
| Set a slider to a new value | 0.75 ms | 9.4 ms |
| Read a variable of 5 000 turtles | 3.6 ms | 17 ms |
| Read a patch variable of the whole world (51 x 51) | 4.1 ms | 36 ms |
| Write a patch variable of the whole world (51 x 51) | 97 ms | 107 ms |
| Set up, run 200 steps and record 2 numbers at each | 184 ms | 277 ms |

| Same work, NetLogo 6.2.2 | netlogopy | pynetlogo |
|---|---|---|
| Start NetLogo and open the model | 10.4 s | 9.8 s |
| Read one number: `count sheep` | 0.10 ms | 11 ms |
| Run one step: `go` | 4.5 ms | 10 ms |
| Set a slider to a new value | 0.73 ms | 7.7 ms |
| Read a variable of 5 000 turtles | 4.5 ms | 12 ms |
| Read a patch variable of the whole world (51 x 51) | 3.8 ms | 31 ms |
| Write a patch variable of the whole world (51 x 51) | 106 ms | 284 ms |
| Set up, run 200 steps and record 2 numbers at each | 224 ms | 247 ms |

What the table says: starting takes the same time, and so does writing a
whole grid on NetLogo 7. A single call (read a number, make a step, set a
slider) is where the two differ most, because netlogopy keeps the compiled
code of a call; pynetlogo's times are those of a call compiled each time. The machine was
busy during this run, which lengthens every time on both sides: the ratios
matter more than the milliseconds. Run the script to measure on your own
machine.

## The NetLogo window

netlogopy opens the full NetLogo application with `NetLogo(gui=True)`: the
view, the widgets, the plots and the Code tab. Python can also add widgets
to the interface ([Interface widgets](guide/widgets.md)) and press its buttons.
A runtime error in code run from Python comes back to Python as
`NetLogoRuntimeError` instead of opening NetLogo's error dialog.

On macOS, Java's windows need the main thread of Python. netlogopy gives it to
them with `run_with_window` ([Installation](installation.md#the-window-on-macos));
this is not tested, we have no Mac. pynetlogo's documentation says its window
does not work on macOS. Headless sessions work with both.

## License

netlogopy is MIT: it can be used in any project, open or closed.
pynetlogo is BSD-3-Clause, also permissive.

## When to pick which

- **netlogopy**: the NetLogo window driven from Python, agents as Python
  objects, background runs (`start` / `pause` / `stop`), widgets added from
  Python, parallel experiments in one process, the BehaviorSpace experiments
  of a model, sensitivity analysis and calibration in one call, a Gymnasium
  environment.
- **pynetlogo**: existing code written for it, or the EMA Workbench, which
  uses it as its NetLogo connector.

Both run NetLogo 6 and NetLogo 7.

## Sources

- pynetlogo: [documentation](https://pynetlogo.readthedocs.io),
  [repository](https://github.com/quaquel/pyNetLogo),
  [PyPI](https://pypi.org/project/pynetlogo/), paper: Jaxa-Rozen and
  Kwakkel, [*PyNetLogo: Linking NetLogo with Python*](https://www.jasss.org/21/2/4.html),
  JASSS 21(2), 2018.
