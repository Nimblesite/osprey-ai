#!/usr/bin/env python3
"""Check GPT-2 in both flavors [FLAVOR-PYTHON-GPU]: the tensors against the independent oracle, the two handlers, every
kernel's device form, each failure, and the generators' bytes against each other.

    scripts/gpt2.py --compiler BIN             no checkpoint needed
    scripts/gpt2.py --compiler BIN --weights   only the published checkpoint's parity (`make _gpt2-parity`)

On macOS the tensors and the parity also run on Metal and OpenCL: a run that fell back to the host fails.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from functools import partial
from pathlib import Path

import gpt2_cases as cases
import gpt2_oracle
import suites

GPT2 = suites.EXAMPLES / "llms/gpt2"
PORT = GPT2 / "python"
WORK = suites.ROOT / "target/gpt2-checks"
FIXTURE = Path(__file__).resolve().parent / "fixtures/transformer.safetensors"
DEVICES = ["metal", "opencl"] if sys.platform == "darwin" else []
ABSENT = {"opencl": "osprey_matmul32: OpenCL: "}
"""What a machine without the device answers. CI's runners have no OpenCL GPU, so there it must fail loudly."""
CPU = "host" if sys.platform != "darwin" else "metal"


def run(compiler: Path, project: Path, device: str, stdin: str = "", *flags: str) -> subprocess.CompletedProcess[str]:
    command = [str(compiler), str(project), *(flags or ("--run", "--quiet", "--memory=arc"))]
    env = dict(os.environ, OSPREY_GPU=device, OSPREY_ARC_DEBUG="1")
    return subprocess.run(command, cwd=suites.ROOT, env=env, input=stdin, capture_output=True, encoding="utf-8", timeout=suites.TIMEOUT, check=False)


def llvm(compiler: Path, project: Path) -> str:
    result = run(compiler, project, "host", "", "--llvm")
    return result.stdout if result.returncode == 0 else ""


def project(name: str, source: str, flavor: str = "osp") -> Path:
    """A project under target/ whose entry is `source`, over that flavor's own GPT-2 modules."""
    directory = WORK / name
    directory.mkdir(parents=True, exist_ok=True)
    relative = lambda path: os.path.relpath(path, directory)
    lines = ["[project]", f'name = "{name}"', f'entry = "main.{flavor}"']
    if flavor == "py":
        sources = [relative(PORT / f"{module}.py") for module in ("backends", "cpu", "gpu", "model")]
        lines += [f"source_roots = {json.dumps(['.', relative(PORT)])}", f"python_sources = {json.dumps(sources)}"]
    else:
        lines += [f"source_roots = {json.dumps([relative(GPT2 / 'model'), '.'])}", f'default_namespace = "{name}"']
    (directory / "osprey.toml").write_text("\n".join(lines) + "\n")
    (directory / f"main.{flavor}").write_text(source.replace("@FIXTURE@", str(FIXTURE)))
    return directory


def printed(result: subprocess.CompletedProcess[str], wanted: str) -> list[str]:
    problems = [] if result.returncode == 0 else [f"exit {result.returncode}: {result.stderr[-2000:]}"]
    return problems + ([] if result.stdout == wanted else [f"printed {result.stdout!r}, not {wanted!r}"])


def oracle(compiler: Path, device: str) -> list[str]:
    try:
        gpt2_oracle.check(compiler, device)
    except AssertionError as error:
        return [str(error)]
    return []


def handler(compiler: Path, module: str, name: str, flavor: str) -> list[str]:
    """The CPU handler reaches no GPU symbol, even where any GPU call would fail; the GPU handler never the host loader."""
    template = cases.SQUARE_OSP if flavor == "osp" else cases.SQUARE_PY
    built = project(f"{module}_{flavor}".lower(), template.replace("@MODULE@", module).replace("@HANDLER@", name), flavor)
    ir, cpu = llvm(compiler, built), module == "Cpu"
    has = ["@osprey_load_tensor("] if cpu else ["@osprey_gpu_load_tensor(", "@osprey_gpu_matmul("]
    lacks = "osprey_gpu_" if cpu else "osprey_load_tensor"
    problems = [f"the IR lacks {symbol}" for symbol in has if symbol not in ir] + ([f"the IR names {lacks}"] if lacks in ir else [])
    result = run(compiler, built, "invalid" if cpu else "host")
    return problems + printed(result, f"{'lists' if cpu else 'host'} -1.75 7.0\n")


def device_forms(compiler: Path, program: str) -> list[str]:
    """[GPU-BACKEND-DEVICE] Every kernel launches on a device and none is declined to the CPU."""
    ir = llvm(compiler, GPT2 / program)
    problems = [] if "call i32 @osprey_gpu_launch(" in ir else ["no device launch"]
    return problems + (["a kernel has no device form"] if "@osprey_gpu_declined" in ir else [])


def failed_dispatch(compiler: Path, device: str, reason: str) -> list[str]:
    """[FAILURE-EXPLICIT] A failed product stops the run with the runtime's reason, never an empty matrix or no output."""
    result = run(compiler, project(f"failure_{device}", cases.FAILED_DISPATCH), device)
    stopped = result.stdout.startswith(reason) and result.stdout.count("\n") == 1
    return [] if result.returncode == 0 and stopped else [f"exit {result.returncode}, printed {result.stdout!r}\n{result.stderr[-2000:]}"]


def only_python() -> list[str]:
    """The Python port holds no Osprey-flavor source and its source roots never leave it."""
    strays = [f"{path} is an Osprey-flavor source inside the Python port" for path in PORT.rglob("*.osp*")]
    manifest = PORT / "generate/osprey.toml"
    roots = re.findall(r'"([^"]+)"', re.search(r"^source_roots = \[(.*)\]", manifest.read_text(), re.MULTILINE)[1])
    return strays + [f"source root {root} leaves the port" for root in roots if not (manifest.parent / root).resolve().is_relative_to(PORT)]


def agree(compiler: Path, stdin: str, device: str, begins: str, holds: str = "") -> list[str]:
    """Both generators exit cleanly on `stdin` and print the same bytes, which start and contain what they should."""
    default, python = (run(compiler, GPT2 / path, device, stdin) for path in ("generate", "python/generate"))
    problems = [
        f"{name}: exit {result.returncode}: {result.stderr[-2000:]}" for name, result in (("default", default), ("python", python)) if result.returncode
    ]
    if default.stdout != python.stdout:
        problems.append(f"python printed {python.stdout!r}, default {default.stdout!r}")
    return problems + ([] if python.stdout.startswith(begins) and holds in python.stdout else [f"unexpected output {python.stdout!r}"])


def checks(compiler: Path, devices: list[str]) -> list[tuple[str, object]]:
    handlers = [("Cpu", "onLists", "osp"), ("Cpu", "on_lists", "py"), ("Gpu", "onGpu", "osp"), ("Gpu", "on_gpu", "py")]
    return [
        *((f"gpt2/oracle [{device}]", partial(oracle, compiler, device)) for device in ["host", *devices]),
        *((f"gpt2/{module} handler [{flavor}]", partial(handler, compiler, module, name, flavor)) for module, name, flavor in handlers),
        *((f"gpt2/device forms [{name}]", partial(device_forms, compiler, name)) for name in ("generate", "train", "python/generate")),
        ("gpt2/float32 maximum", lambda: printed(run(compiler, project("maximum", cases.MAXIMUM), CPU), "1.25 1\n")),
        ("gpt2/failed dispatch", partial(failed_dispatch, compiler, "invalid", "gpu: device selection: unknown backend")),
        *((f"gpt2/absent device [{device}]", partial(failed_dispatch, compiler, device, reason)) for device, reason in ABSENT.items() if device not in devices),
        ("gpt2/arithmetic faults", lambda: printed(run(compiler, project("arithmetic", cases.ARITHMETIC_FAULTS), "host"), cases.ARITHMETIC_REPORT)),
        ("gpt2/only Python sources", only_python),
        (
            "gpt2/unknown backend",
            partial(agree, compiler, "The capital of France is\nnot a count\nnowhere\n", "host", "unknown backend `nowhere`: choose gpu or lists\n"),
        ),
    ]


def parity(compiler: Path, devices: list[str]) -> list[tuple[str, object]]:
    france = "The capital of France is\n20\ngpu\n"
    return [
        *(
            (f"gpt2/parity [{device}]", partial(agree, compiler, france, device, f"gpt2 (124M) on {device}", "\ngenerated 20 tokens\n"))
            for device in ["host", *devices]
        ),
        ("gpt2/parity [lists]", partial(agree, compiler, "Melbourne is the capital of\n1\nlists\n", "host", "gpt2 (124M) on lists", "\ngenerated 1 tokens\n")),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--weights", action="store_true")
    parser.add_argument("--devices", nargs="*", default=DEVICES, choices=DEVICES, help="GPU devices beside the host (default: all here)")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    compiler = args.compiler.resolve()
    return 1 if suites.run_all(parity(compiler, args.devices) if args.weights else checks(compiler, args.devices), 1 if args.weights else 4) else 0


if __name__ == "__main__":
    sys.exit(main())
