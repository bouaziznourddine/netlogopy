# Comparison with other libraries

Libraries that are named next to netlogopy do three different jobs:

1. **drive NetLogo from Python**: netlogopy, pynetlogo, NL4Py;
2. **connect NetLogo to something else**: nlrx and RNetLogo (from R), and
   NetLogo's own Python extension (Python called from NetLogo code);
3. **simulate without NetLogo**: Mesa, AgentPy, Repast4Py, SimPy, Agents.jl,
   Concordia. They replace NetLogo, they do not drive it.

netlogopy is in the first group. The page compares it inside its group, then
says when a library of another group is the better choice.

What is said of the other libraries comes from their own documentation and
package pages, read on 29 November 2026; the links are at the end. Tell us in
an [issue](https://github.com/bouaziznourddine/netlogopy/issues) if a line
is out of date.

## Driving NetLogo from Python

| | netlogopy 1.1 | pynetlogo 0.5.2 | NL4Py 0.9.0 |
|---|---|---|---|
| Latest release | November 2026 | February 2024 | June 2021 |
| License | MIT | BSD-3-Clause | GPL-3.0 |
| How NetLogo runs | JVM inside the Python process (JPype) | JVM inside the Python process (JPype), through a Java bridge | a separate Java server, reached through Py4J |
| NetLogo versions | 6.x and 7.x, both tested at each change | 6.1 and newer; reported to work with 7 | 6.0, 6.1 and 6.2 (with Java 8) |
| NetLogo window | yes (Windows, Linux; macOS not tested) | yes (not macOS) | yes |
| Several models at once | any number of headless sessions, in threads | no built-in way; its examples use ipyparallel or multiprocessing | several headless workspaces on the server |
| Agents as Python objects | `Turtle`, `Patch`, `Link` | no | no |
| Parameter sweeps in parallel | `run_experiment` | written by the user | `run_experiment` |
| BehaviorSpace experiments of the model | `run_behaviorspace` | no | no |
| Designs, sensitivity, calibration | `latin_hypercube`, `sensitivity`, `calibrate` | examples with SALib, written by the user | an example of calibration with DEAP, written by the user |
| Reading without changing the run | yes | not documented | not documented |
| Background runs, pause, resume | yes | no | no |
| Interface widgets from Python | yes | no | no |
| Reinforcement learning | Gymnasium environment | no | no |
| Jupyter | a session displays its view | no | no |

Time per call, measured against pynetlogo: see
[Why netlogopy](why.md#speed-compared-with-pynetlogo). NL4Py was not
measured: its last release is from 2021 (last change to its repository in May 2022)
and it was not installed for this page.

netlogopy 0.x was built on NL4Py; version 1.0 replaced it with a direct link
to NetLogo, which is also what lets netlogopy be MIT.

## Connecting NetLogo to something else

| | What it does | Language | NetLogo | Latest release | License |
|---|---|---|---|---|---|
| [nlrx](https://docs.ropensci.org/nlrx/) 0.5.0 | writes BehaviorSpace experiments as XML, runs them headless, analyses the results; many designs (Latin hypercube, Sobol, Morris, eFAST, optimisation) | R | 7.0.0 and newer | November 2026 | GPL-3 |
| [RNetLogo](https://cran.r-project.org/package=RNetLogo) 1.0-4 | commands and reporters from R, with or without the window | R | the versions of 2017 | June 2017 | GPL-2 |
| [NetLogo's Python extension](https://github.com/NetLogo/Python-Extension) | the other direction: NetLogo code calls Python (`py:run`, `py:runresult`) | NetLogo | bundled with NetLogo | with NetLogo | see its repository |

- **You work in R**: nlrx is the reference, and its experiment designs are the
  model for `run_behaviorspace`, `latin_hypercube`, `sensitivity` and
  `calibrate` in netlogopy. nlrx runs whole experiments; it does not step a
  model from R or show its window.
- **The model should stay in charge and only call a Python function**, for
  example a NumPy computation at each tick: use the Python extension. With
  netlogopy it is Python that is in charge and NetLogo that is called.

## Simulating without NetLogo

These libraries are not alternatives to netlogopy but to NetLogo itself: the
model is written in their language, and none of them opens a `.nlogo` file.

| | The model is written in | For | Latest release | License |
|---|---|---|---|---|
| [Mesa](https://mesa.readthedocs.io) 3.5.4 | Python (3.12+) | agent-based models in pure Python, with a browser visualisation | November 2026 | Apache-2.0 |
| [AgentPy](https://agentpy.readthedocs.io) 0.1.5 | Python | agent-based models with experiments and sensitivity analysis built in | December 2021 | BSD-3-Clause |
| [Repast4Py](https://repast.github.io/repast4py.site/) 1.3.1 | Python, with MPI | very large models spread over a cluster | October 2026 | BSD-3-Clause |
| [SimPy](https://simpy.readthedocs.io) 4.1.2 | Python | discrete-event simulation: queues, resources, processes; not agents on a grid | May 2026 | MIT |
| [Agents.jl](https://juliadynamics.github.io/Agents.jl/stable/) 7.1.0 | Julia | agent-based models, fast | October 2026 | MIT |
| [Concordia](https://github.com/google-deepmind/concordia) 2.4.0 | Python (3.12+) | agents played by language models, in a story told by a "game master" | March 2026 | Apache-2.0 |

What NetLogo, and so netlogopy, gives that they do not: the NetLogo language,
which is short and taught everywhere; a library of hundreds of published
models; the interface, with its view, sliders and plots, without writing any
display code. What they give that NetLogo does not: the whole model in one
language, the tools of that language inside the model, and for Agents.jl and
Repast4Py more speed on very large models.

## Which one

| Your situation | Use |
|---|---|
| The model exists in NetLogo, or you want to write it in NetLogo, and Python does the experiments, the analysis, the learning or the control | **netlogopy** |
| You already have code written for pynetlogo, or you use the EMA Workbench | pynetlogo |
| You work in R | nlrx |
| The NetLogo model only needs to call a Python function | NetLogo's Python extension |
| You want the whole model in Python, and no NetLogo | Mesa |
| Queues, machines, waiting times rather than agents in space | SimPy |
| Millions of agents on a cluster | Repast4Py |
| Speed first, and Julia is fine | Agents.jl |
| A society of language-model agents | Concordia; for a language model that manages a NetLogo model, see [the example](examples.md#language-model) |

Two of these combine well with netlogopy: SimPy can hold the schedule of
events while NetLogo holds the agents in space, and a model can be prototyped
in NetLogo then rewritten in Mesa once it is settled.

## Sources

- pynetlogo: [documentation](https://pynetlogo.readthedocs.io),
  [PyPI](https://pypi.org/project/pynetlogo/),
  [issue 90](https://github.com/quaquel/pyNetLogo/issues/90) for NetLogo 7.
- NL4Py: [repository](https://github.com/chathika/NL4Py),
  [PyPI](https://pypi.org/project/NL4Py/); paper: Gunaratne and Garibay,
  *NL4Py: Agent-based modeling in Python with parallelizable NetLogo
  workspaces*, SoftwareX 16, 2021.
- nlrx: [documentation](https://docs.ropensci.org/nlrx/),
  [CRAN](https://cran.r-project.org/package=nlrx).
- RNetLogo: [CRAN](https://cran.r-project.org/package=RNetLogo).
- NetLogo's Python extension: [repository](https://github.com/NetLogo/Python-Extension).
- Mesa, AgentPy, Repast4Py, SimPy, Concordia: their PyPI pages, for the
  versions, dates and licenses; Agents.jl: its
  [releases](https://github.com/JuliaDynamics/Agents.jl/releases).
