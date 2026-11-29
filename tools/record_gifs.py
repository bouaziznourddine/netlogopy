"""Record the animated GIFs of the documentation from the example scripts.

    python tools/record_gifs.py              # every GIF
    python tools/record_gifs.py job-shop     # only the ones whose name contains "job-shop"

Each example calls ``time.sleep()`` once per animation step.  The script runs
the example as it is, replaces ``time.sleep`` with a recorder that saves the
NetLogo view (or the whole interface, for the widget example) at each step,
and assembles the images into ``docs/assets/gifs/<name>.gif`` with Pillow.
Scripts that never sleep (headless data examples) are recorded at their
``go()`` and ``tick()`` calls instead ("view-ticks"); "views-ticks" does the
same for every session, from its own thread, and puts their views side by
side.  Recordings that open
the window ("interface") should run one per process:

    python tools/record_gifs.py widgets-0x

Needs NetLogo, JPype and Pillow.
"""

import os
import runpy
import shutil
import sys
import tempfile
import threading
import time
import weakref

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "docs", "assets", "gifs")
EXAMPLES = os.path.join(ROOT, "Examples")

# name, script, what to capture, keep one step out of `every`, GIF width
RECORDINGS = [
    ("quickstart", "advanced/28-quickstart.py", "view", 1, 420),
    ("patches-diffuse", "advanced/29-patches-grid.py", "view", 1, 360),
    ("network-layout", "advanced/30-network-layout.py", "view", 1, 420),
    ("job-shop", "advanced/35-job-shop.py", "view", 5, 520),
    ("fire-with-python-agents", "complexe/Fire/Fire.py", "view", 2, 460),
    ("wolf-sheep-with-python-agents", "complexe/Wolf Sheep/Wolf.py", "view", 3, 380),
    ("add-widgets", "advanced/36-add-widgets.py", "interface", 4, 760),
    ("start-pause-stop", "advanced/37-start-pause-stop.py", "view", 2, 340),
    ("python-policy", "advanced/38-python-policy.py", "view", 6, 320),
    ("calibrate-model", "advanced/39-calibrate-model.py", "view", 1, 380),
    ("q-learning", "advanced/40-q-learning.py", "view", 1, 340),
    ("shortest-routes", "advanced/41-shortest-routes.py", "view", 2, 380),
    ("movement", "simple/2-movement.py", "view", 3, 360),
    ("appearance", "simple/3-appearance.py", "view", 2, 360),
    ("first-agents", "simple/1-first-agents.py", "view", 1, 360),
    ("ticks-and-output", "simple/4-ticks-and-output.py", "interface", 1, 760),
    ("widgets-0x", "simple/5-widgets.py", "interface", 1, 760),
    ("plot-0x", "simple/6-plot.py", "interface", 2, 760),
    ("external-model", "complexe/27-external-model.py", "view", 1, 380),
    ("segregation", "advanced/42-segregation.py", "view", 1, 360),
    ("evacuation", "advanced/43-evacuation.py", "view", 2, 440),
    ("wealth-tax", "advanced/44-wealth-tax.py", "view", 3, 300),
    ("draw-netlogopy", "advanced/45-draw-netlogopy.py", "view", 1, 720),
    # scripts without time.sleep(): a frame every `every` go() / tick()
    ("collect-data", "advanced/31-collect-data.py", "view-ticks", 6, 300),
    ("export-import", "advanced/34-export-import.py", "view-ticks", 1, 360),
    ("experiment", "advanced/32-experiment.py", "view", 2, 360),
    # several sessions at once, in threads: their views side by side
    ("two-models", "advanced/33-two-models.py", "views-ticks", 3, 560),
    # runs made step by step by netlogopy (a Gymnasium environment, run_until): a frame every `every` steps
    ("gym-environment", "advanced/47-gym-environment.py", "view-steps", 10, 380),
    ("language-model", "advanced/48-language-model-agent.py", "view-ticks", 1, 380),
]
FRAME_MS = 80          # time per frame in the GIF
HOLD_MS = 1500         # last frame, and the final pause of each example
MAX_FRAMES = 160


class Recorder:
    def __init__(self, capture, every, folder):
        self.capture, self.every, self.folder = capture, every, folder
        self.sessions = []
        self.frames = []
        self.steps = 0
        self.lock = threading.Lock()
        self.latest, self.order, self.counts = {}, [], {}

    def session(self):
        alive = [ref() for ref in self.sessions]
        alive = [nl for nl in alive if nl is not None and not nl.closed]
        return alive[-1] if alive else None

    def snap(self, hold=False):
        nl = self.session()
        if nl is None or len(self.frames) >= MAX_FRAMES:
            return
        path = os.path.join(self.folder, f"{len(self.frames):04d}.png")
        try:
            if self.capture == "interface":
                nl.export_interface(path)
            else:
                nl.export_view(path)
        except Exception:                   # a world that is being rebuilt: skip the frame
            return
        self.frames.append((path, HOLD_MS if hold else FRAME_MS))

    def snap_views(self, nl):
        """views-ticks: save this session's view, then all latest views side by side."""
        from PIL import Image
        own = os.path.join(self.folder, f"view-{id(nl)}.png")
        try:
            nl.export_view(own)
            image = Image.open(own)
            image.load()
        except Exception:
            return
        with self.lock:
            if len(self.frames) >= MAX_FRAMES:
                return
            self.latest[id(nl)] = image
            views = [self.latest[key] for key in sorted(self.latest, key=self.order.index)]
            height = max(view.height for view in views)
            views = [view.resize((round(view.width * height / view.height), height)) for view in views]
            gap = 8
            frame = Image.new("RGB", (sum(v.width for v in views) + gap * (len(views) - 1), height), "white")
            x = 0
            for view in views:
                frame.paste(view, (x, 0))
                x += view.width + gap
            path = os.path.join(self.folder, f"{len(self.frames):04d}.png")
            frame.save(path)
            self.frames.append((path, FRAME_MS))

    def sleep(self, seconds):
        if seconds >= 1:                    # the pause at the end of an example
            self.snap(hold=True)
            return
        self.steps += 1
        if self.steps % self.every == 0:
            self.snap()


def record(name, script, capture, every, width):
    from netlogopy import core
    folder = tempfile.mkdtemp(prefix=f"netlogopy-{name}-")
    recorder = Recorder(capture, every, folder)
    original_init, original_sleep, original_close = core.NetLogo.__init__, time.sleep, core.NetLogo.close
    original_go, original_tick, original_step = core.NetLogo.go, core.NetLogo.tick, core.NetLogo._step

    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        recorder.sessions.append(weakref.ref(self))

    def close(self):
        if capture != "views-ticks" and recorder.session() is self and recorder.steps:
            recorder.snap(hold=True)        # the final state, held (not helper sessions)
        original_close(self)

    def stepped(original):
        def step(self, *args, **kwargs):
            result = original(self, *args, **kwargs)
            if capture == "views-ticks":
                key = id(self)
                with recorder.lock:
                    if key not in recorder.order:
                        recorder.order.append(key)
                    recorder.counts[key] = recorder.counts.get(key, 0) + 1
                    due = recorder.counts[key] % every == 0
                if due:
                    recorder.snap_views(self)
            elif recorder.session() is self:
                recorder.sleep(0)
            return result
        return step

    if capture.startswith("view"):
        os.environ["NETLOGOPY_HEADLESS"] = "1"
    else:
        os.environ.pop("NETLOGOPY_HEADLESS", None)
    core.NetLogo.__init__, core.NetLogo.close, time.sleep = init, close, recorder.sleep
    if capture.endswith("-ticks"):
        core.NetLogo.go, core.NetLogo.tick = stepped(original_go), stepped(original_tick)
    if capture.endswith("-steps"):
        core.NetLogo._step = stepped(original_step)
    cwd = os.getcwd()
    try:
        os.chdir(folder)
        runpy.run_path(os.path.join(EXAMPLES, script), run_name="__main__")
    finally:
        os.chdir(cwd)
        core.NetLogo.__init__, core.NetLogo.close, time.sleep = original_init, original_close, original_sleep
        core.NetLogo.go, core.NetLogo.tick, core.NetLogo._step = original_go, original_tick, original_step
    try:
        return assemble(name, recorder.frames, width)
    finally:
        shutil.rmtree(folder, ignore_errors=True)       # hundreds of frames per example


def assemble(name, frames, width):
    from PIL import Image
    if not frames:
        raise RuntimeError(f"{name}: no frame recorded")
    images, durations = [], []
    last = Image.open(frames[-1][0])
    size = (width, round(last.height * width / last.width))     # every frame at the final size
    for path, duration in frames:
        images.append(Image.open(path).convert("RGB").resize(size, Image.LANCZOS))
        durations.append(duration)
    durations[-1] = HOLD_MS
    # one palette for the whole GIF, from frames spread over the recording
    samples = images[::max(1, len(images) // 6)] + [images[-1]]
    mosaic = Image.new("RGB", (size[0], size[1] * len(samples)))
    for index, image in enumerate(samples):
        mosaic.paste(image, (0, size[1] * index))
    palette = mosaic.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    frames_p = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in images]
    os.makedirs(OUT, exist_ok=True)
    target = os.path.join(OUT, f"{name}.gif")
    frames_p[0].save(target, save_all=True, append_images=frames_p[1:], duration=durations,
                     loop=0, optimize=True, disposal=1)
    return target, len(frames_p), os.path.getsize(target)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for name, script, capture, every, width in RECORDINGS:
        if wanted and not any(word in name for word in wanted):
            continue
        started = time.monotonic()
        target, count, size = record(name, script, capture, every, width)
        print(f"{os.path.relpath(target, ROOT)}: {count} frames, {size / 1e6:.2f} MB, "
              f"{time.monotonic() - started:.0f} s", flush=True)
