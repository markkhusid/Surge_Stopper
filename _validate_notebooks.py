"""Execute every notebook and store stdout plus PNG and GIF outputs.

pytest does not call this. This is the run that launches ngspice, KiCad,
KiTherm's report, LTspice in notebook 05, and BetterSPICE in notebook 13.
"""

from __future__ import annotations

import base64
import io
import json
import os
import sys
import traceback
import types
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

os.environ["MPLBACKEND"] = "Agg"

ROOT = Path(__file__).resolve().parent
NB = ROOT / "notebooks"


class _Image:
    def __init__(self, data=None, url=None, filename=None, format=None, embed=None,
                 width=None, height=None, retina=None, unconfined=None, metadata=None, alt=None):
        self.filename = filename
        self.data = data


class _Capture:
    def __init__(self) -> None:
        self.images: list[_Image] = []

    def display(self, *objs, **_kwargs) -> None:
        for obj in objs:
            if isinstance(obj, _Image):
                self.images.append(obj)
                continue
            text = obj.to_string() if hasattr(obj, "to_string") else str(obj)
            print(text)


def _install_display(capture: _Capture) -> None:
    ipython = types.ModuleType("IPython")

    def get_ipython():
        return None

    ipython.get_ipython = get_ipython
    ipython.version_info = (8, 0, 0)
    display_mod = types.ModuleType("IPython.display")
    display_mod.Image = _Image
    display_mod.display = capture.display
    ipython.display = display_mod
    sys.modules["IPython"] = ipython
    sys.modules["IPython.display"] = display_mod


def _image_output(image: _Image) -> dict | None:
    if image.filename:
        raw = Path(image.filename).read_bytes()
    elif image.data:
        raw = image.data if isinstance(image.data, bytes) else base64.b64decode(image.data)
    else:
        return None
    if raw.startswith(b"\x89PNG"):
        mime = "image/png"
    elif raw.startswith((b"GIF87a", b"GIF89a")):
        mime = "image/gif"
    elif str(image.filename or "").lower().endswith(".gif"):
        mime = "image/gif"
    else:
        mime = "image/png"
    return {
        "output_type": "display_data",
        "metadata": {},
        "data": {
            mime: base64.b64encode(raw).decode("ascii"),
            "text/plain": image.filename or mime,
        },
    }


def _drop_magics(source: str) -> str:
    """Notebooks start with ``%matplotlib inline``. exec() cannot run that line."""
    kept = []
    for line in source.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("%") or stripped.startswith("!"):
            continue
        kept.append(line)
    return "\n".join(kept)


def main() -> int:
    failures = []
    capture = _Capture()
    _install_display(capture)
    wanted = sys.argv[1:]
    paths = sorted(NB.glob("*.ipynb"))
    if wanted:
        paths = [path for path in paths if any(path.name.startswith(name) for name in wanted)]
    for path in paths:
        nb = json.loads(path.read_text(encoding="utf-8"))
        ns: dict = {"__name__": "__main__"}
        print("==", path.name, flush=True)
        for index, cell in enumerate(nb["cells"]):
            if cell["cell_type"] != "code":
                continue
            source = _drop_magics("".join(cell["source"]))
            buf = io.StringIO()
            capture.images.clear()
            try:
                with redirect_stdout(buf), redirect_stderr(buf):
                    exec(compile(source, f"{path.name}:{index}", "exec"), ns, ns)
            except Exception:
                buf.write(traceback.format_exc())
                failures.append(path.name)
                print(buf.getvalue()[-2000:], flush=True)
                text = buf.getvalue()
                cell["outputs"] = [{
                    "output_type": "stream",
                    "name": "stdout",
                    "text": text.splitlines(keepends=True) or [text],
                }]
                cell["execution_count"] = index + 1
                path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
                break
            text = buf.getvalue()
            outputs = []
            if text:
                outputs.append({
                    "output_type": "stream",
                    "name": "stdout",
                    "text": text.splitlines(keepends=True) or [text],
                })
            for image in capture.images:
                item = _image_output(image)
                if item:
                    outputs.append(item)
            cell["outputs"] = outputs
            cell["execution_count"] = index + 1
            print(f"  cell {index}: {len(capture.images)} image(s)", flush=True)
        path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
        if path.name in failures:
            break
    if failures:
        print("FAILED", failures)
        return 1
    print("notebooks executed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
