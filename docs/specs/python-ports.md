# Python-flavor package ports

[`src/osprey/packages`](../../src/osprey/packages) holds Osprey ports of popular AI and scientific CPython packages, written in the [Python flavor](https://github.com/Nimblesite/osprey/blob/main/docs/specs/language/0041-PythonFlavorSyntax.md) and tested against the real packages. The general port contract for osprey's own ports (`re`, `jinja2`, `fastapi`, `testing`) stays in [osprey's spec 0043](https://github.com/Nimblesite/osprey/blob/main/docs/specs/ecosystem/0043-PythonFlavorPorts.md); this file is the contract for every package here.

## What a port is — [PORT-SCOPE]

A port is an Osprey package that reimplements selected APIs and numerical behavior of one named CPython package, such as numpy, torch or tiktoken. It is Osprey source in the Python flavor. It is compiled by `osprey` and runs with no CPython interpreter, no Python interop ([spec 0042](https://github.com/Nimblesite/osprey/blob/main/docs/specs/platforms/0042-PythonInterop.md)) and no binding to the original package's C or CUDA code. Calling CPython from a port is rejected in review. Interop is how an Osprey program reaches a package that has not been ported, not how a port is built.

A port keeps the original's names and argument order wherever the Python flavor can spell them. A Python call `np.sum(a, axis=0)` becomes `Array.sum_axis(a, 0)` only where Osprey cannot express the original: optional arguments, `None` sentinels, keyword-only defaults, operator overloading and in-place mutation. Values are immutable. Expected failure is a `Result`, never an exception. Integer arithmetic aborts `Arith` and leaves `attempt(lambda: ...)` (`try`) to the caller, as every Osprey library does ([spec 0037](https://github.com/Nimblesite/osprey/blob/main/docs/specs/language/0037-ArithmeticEffects.md); [`TrySurfaceProofs.lean`](https://github.com/Nimblesite/osprey/blob/main/src/toolchain/benchmarks/proof/error-model/TrySurfaceProofs.lean), [`DocAuditProofs.lean`](https://github.com/Nimblesite/osprey/blob/main/src/toolchain/benchmarks/proof/error-model/DocAuditProofs.lean) `all_five_flavors_lower_try_identically`). Each package's `README.md` names the original package and the version it was compared with, maps every ported function to its original, and lists each divergence with the reason.

A port is behaviourally compatible where its suite says so and nowhere else. Python spelling alone is not a compatibility promise ([FLAVOR-PYTHON-BOUNDARY]).

## Layout — [PORT-LAYOUT]

```text
src/osprey/packages/<name>/
  osprey.toml            [project] with python_sources, [package], [dependencies]
  README.md              original package and version, API map, divergences
  src/*.py               the port: `# osprey: namespace=<name>` and one module per file
  tests/osprey.toml      the suite project; entry main.py
  tests/main.py          the assertions, reported through @osprey/testing
  tests/expected.py      generated Osprey constants module holding the oracle's values
  tests/expected_output.txt   the golden transcript
  hunt/                  optional `osprey hunt` drivers ([PORT-HUNT])
```

The namespace is the Python package's import name. Each Python submodule or concept becomes one Osprey module with a PascalCase name, so `from numpy import Linalg` reaches `numpy.linalg`. Functions keep their Python snake_case names. Files stay under 500 lines and functions under 20.

`[project].python_sources` lists every `.py` file the project compiles. Every `.py` file in a package tree is Python-flavor Osprey and begins with `# osprey: flavor=python`, because a release refuses any other `.py` file ([PACKAGE-SOURCE-CANONICAL]). The CPython oracle for a package therefore sits beside its sources as `oracle/<name>.cpython`: an ordinary CPython script whose suffix is not `.py`, shipped with the package together with the notices for anything it retains. A dependency on another port appears both in `[dependencies]`, for the registry, and as a `source_roots` and `python_sources` entry in the suite project. The suite entry needs the latter until projects resolve dependencies themselves.

## Device placement — [PORT-DEVICE]

A port that computes over tensors performs a static storage effect and never names a buffer type, as the GPT-2 port's `Tensor` effect does ([FLAVOR-PYTHON-GPU], [STAGE-BACKEND]). A host handler answers it with lists. A GPU handler answers it with `GpuBuffer` operations, and those kernels run on Metal or OpenCL when `OSPREY_GPU` selects a device ([spec 0034](https://github.com/Nimblesite/osprey/blob/main/docs/specs/runtime/0034-GPUComputation.md)). The handler the program installs decides where arithmetic runs: there is one body for both, with no CuPy-style duplicate API. Each such suite runs its assertions under both handlers. Kernel purity, scalar elements, explicit transfers and arithmetic at the declared element width follow spec 0034. A port states the numeric type its tests exercise; conversion to binary32 is `toFloat32`, and conversion to binary16 is `toFloat16` ([BUILTIN-CONVERT-FLOAT](https://github.com/Nimblesite/osprey/blob/main/docs/specs/runtime/0012-Built-InFunctions.md)).

A port whose arithmetic is written as the GPU builtins' kernels (`gpuMap`, `gpuMatMul`, `gpuMatMulQuant`, `gpuMapFile`) meets the one-body rule through the runtime instead of a port-level effect: the same kernel bodies run on the host when no device is selected and on Metal or OpenCL when `OSPREY_GPU` names one, so the device selection is the handler. Such a port names `GpuBuffer` in its types, and its suite must be run and receipted both without `OSPREY_GPU` and with a real device; a host-only run proves nothing about the device. The `qwen3_5` model (`src/osprey/examples/llms/qwen/model`) is this kind of port: a decode step dispatches about 2,000 kernels, and a storage effect in front of each would add a dispatch layer with no second implementation behind it (decided 2026-11-07, the local coding model plan Phase 3).

## Tests against the real package — [PORT-TEST-ORACLE]

Every assertion compares the port with a value that the real CPython package computed. `src/osprey/packages/<name>/oracle/<name>.cpython` imports the original package, computes each case in its `main()` and writes `tests/expected.py`, a Python-flavor constants module, through the shared writer `scripts/oracle/expected_module.cpython`, which documents every constant. It records the CPython version and the package versions in its docstring. An oracle runs as `python -I scripts/oracle/oracle.cpython <name>`: the runner keeps `oracle/` off `sys.path`, because an oracle is named after the package it imports (`numpy.cpython`, `torch.cpython`, `re.cpython`) and would otherwise import itself. The oracle runs in a development virtual environment, not in CI. CI compares against the committed `expected.py`, so it needs neither CPython nor the package. Regenerating `expected.py` must be deterministic, so a case that the original computes from random state seeds it explicitly.

Integers, booleans, strings, shapes and token ids compare exactly. Floats compare with numpy's `isclose` rule, `abs(got - want) <= atol + rtol * abs(want)`, with equal infinities equal, opposite infinities unequal and NaN equal to NaN. A case states its own `rtol` and `atol`. A value computed only from `+ - * /` and `sqrt` is correctly rounded on every host, so the original's float64 result is compared at `rtol = 1e-12` or tighter. Values downstream of `exp`, `ln` or `tanh` differ in the last digits between libm implementations ([BUILTIN-MATH]) and use `rtol = 1e-9`. A looser tolerance names its reason beside the case. A port never weakens a tolerance to pass, and never copies the port's own output into `expected.py`.

## Upstream test parity — [PORT-UPSTREAM-TEST-PARITY]

A passing golden or high line coverage does not establish upstream behavioral parity. For each supported public API, record the pinned upstream test source/version and map its input families to assertions in the existing end-to-end suite. Include invalid inputs, interacting options, asymmetric values, empty/singleton cases, Unicode and numerical boundaries where relevant. Preserve old assertions when expanding a corpus. Counts describe the measured corpus, never an unmeasured whole upstream suite; missing families and unsupported APIs remain explicit unfinished work. Reference expectations come from the real pinned upstream implementation under [PORT-TEST-ORACLE].

## The suite — [PORT-SUITE]

`scripts/test.py` runs every package in `src/osprey/packages` except the two laid from the registry (`testing`, `jinja2`), the three application ports and the Qwen model on the released compiler, under GC and ARC. Each run must exit 0, print exactly `expected_output.txt` (one `ok <case>` line per assertion and a final `N passed, 0 failed`) and, under ARC, exit with zero live objects.

A suite wraps its assertions in `attempt(lambda: ...)` (`try`), so an overflow or zero division becomes an `Error` that fails the case and breaks the golden. `scripts/check-packages.py` needs no compiler and requires of every package: an `@osprey/<name>` `[package]`, a README, every `python_sources` path inside a `source_roots` entry, every `.py` file to begin with `# osprey: flavor=python`, `tests/expected.py` to name the oracle that wrote it, every `__all__` export to be named by the suite, and each licence, notice and upstream credit to match `license-audit.json` ([PACKAGE-LICENSES]).

## Coverage — [PKG-COVERAGE-GATE]

The GC run of each suite records line coverage, and `scripts/coverage.py` holds each package to its floor in `scripts/coverage-thresholds.json`. Only the package's own `src/` lines count, a source file missing from the report fails, and a floor only goes up. Line coverage is not branch coverage or a proof of correctness.

## Bug hunts — [PORT-HUNT]

Code that consumes input, such as tokenizers, pattern parsers and shape and index validation, gets `osprey hunt` drivers ([SymbolicExecution](https://github.com/Nimblesite/osprey/blob/main/docs/specs/tooling/SymbolicExecution.md)). Each driver is its own project under `hunt/<driver>/`, which compiles the package's sources and reads its input from stdin to drive the public API. Numeric drivers mix symbolic values with concrete NaN, infinities, huge and subnormal values, so the non-finite paths are explored on every run. A driver installs no `@control` handler: each resumable control region runs on its own thread, which symbolic execution cannot follow ([SYMEX-MOCK-UNSUPPORTED](https://github.com/Nimblesite/osprey/blob/main/docs/specs/tooling/SymbolicExecution.md)). A driver wraps its work in `attempt(lambda: ...)` (`try`), so a fault is a `Error` the hunt reports. The package README records each driver, the paths explored and the findings. Hunt explores paths within the configured symbolic inputs, runtime models and resource budgets. Record incomplete paths, unsupported operations and budget exhaustion; a run with no findings is not a proof that the port is correct. Each finding that reproduces natively is fixed in the port, or in the compiler when the compiler is at fault, and becomes a regression case in the suite. A finding that does not reproduce is recorded in the package README. Numerical code without parsed input is hunted adversarially instead: edge shapes, empty and singleton axes, infinities and NaN, and extreme magnitudes are added as oracle cases.

## Publication — [PORT-PUBLISH]

Each port publishes as `@osprey/<name>` through `.github/workflows/publish-packages.yml`, from `main` only, after CI passed on that commit, one package at a time. A package whose source has not changed since its last release is skipped ([PACKAGE-PUBLISH-ON-CHANGE]). The registry refuses a `.py` file without `# osprey: flavor=python` and a `python_sources` path outside `source_roots`; `scripts/check-packages.py` fails first.

## Catalog — [PORT-CATALOG]

| Package | Ports | Status |
| --- | --- | --- |
| `@osprey/numpy` | `ndarray` creation, shape, broadcasting, elementwise, reductions, `matmul`, `linalg`, host and GPU handlers | in progress |
| `@osprey/torch` | `Tensor`, `nn.functional`, reverse-mode autograd, `nn` modules, `optim` | in progress |
| `@osprey/micrograd` | Karpathy's micrograd `Value` engine (add, mul, pow, relu, tanh, exp, backward) and `nn` (Neuron, Layer, MLP) against micrograd 0.1.0 and torch (1,670 oracle assertions) | shipped |
| `@osprey/tiktoken` | byte-level BPE encoding, decoding and training | in progress |
| `@osprey/tokenizers` | Hugging Face WordPiece, Unigram and WordLevel models, BERT normalizer, pre-tokenizers, decoders and the BERT template post-processor against tokenizers 0.23.3 (1901 assertions, 1887 of them oracle values) | shipped |
| `@osprey/einops` | `rearrange`, `reduce`, `repeat` patterns | in progress |
| `@osprey/sacrebleu` | BLEU (every smoothing method, effective order, multiple references), chrF2 and chrF++, the `none`/`13a`/`char` tokenizers, against sacrebleu 2.6.0 (3084 oracle assertions) | shipped |
| `@osprey/rouge-score` | `RougeScorer` for rouge1/2/L/Lsum, its tokenizer and nltk's Porter stemmer, against rouge-score 0.1.2 (1137 oracle assertions) | shipped |
| `@osprey/faiss` | `IndexFlatL2`/`IndexFlatIP`, ID maps, selectors, `normalize_L2`, k-means with explicit init, product and scalar quantizers, against faiss-cpu 1.15.1 (482 oracle assertions) | shipped |
| `@osprey/safetensors` | the safetensors header and tensor layout, every dtype, `save` byte-identical | in progress |
| `@osprey/gguf` | GGUF v3 reader, tensor layout and a header read that leaves weights on disk against gguf 0.19.0, plus block decoders from stored bytes to binary32 for the nine tensor types the chosen weights file uses, compared with ggml's own compiled `dequantize_row_*` (758 oracle assertions); the writer stays out of scope until a phase needs it | in progress |
| `@osprey/pydantic-ai` | the pydantic-ai 2.46.0 agent engine: messages and their wire form, `OpenAIChatModel` request/response mapping, `TestModel`, direct requests, the tool-calling `Agent` loop, against pydantic-ai over a mock transport (111 oracle assertions) plus a live DeepSeek agent run judged by a model | shipped |
| `@osprey/scipy` | `scipy.special` functions | in progress |
| `@osprey/sklearn` | metrics, preprocessing and model selection over lists against scikit-learn 1.9.1 (312 oracle assertions) | shipped |
| `@osprey/transformers` | generation layer of transformers 5.20.2 and torch 2.14.1 at binary32: 19 logits processors and warpers, `LogitsProcessorList` order, softmax/argmax/inverse-CDF sampling, stopping criteria, a model-independent `generate` driver (395 oracle assertions and two empty-row controls) | generation shipped; LLaMA/GPT-2 models planned |
| `@osprey/peft` | LoRA adapters | planned; no package source yet |
| `@osprey/bitsandbytes` | int8 absmax and 4-bit NF4 quantization | planned; no package source yet |
| `@osprey/flash-attn` | `flash_attn_func` and `flash_attn_varlen_func` as the online-softmax tiled pass: causal and sliding-window masks, ALiBi, GQA head mapping, log-sum-exp, against torch SDPA in float64 (1035 oracle assertions) | shipped |

A row moves to shipped only when its suite is in [PORT-SUITE] and passes on every backend.
