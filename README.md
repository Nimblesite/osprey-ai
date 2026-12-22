<p align="center">
  <a href="https://www.ospreylang.dev/docs/python/for-ai/"><img src="docs/assets/readme-hero.svg" alt="Osprey AI: Python's AI packages ported to Osprey, with GPT-2 and Qwen3.8 on the CPU, Metal and OpenCL" width="100%"></a>
</p>

<p align="center">
  <a href="https://www.ospreylang.dev/docs/python/for-ai/"><b>Python flavor for AI</b></a> ·
  <a href="https://packages.ospreylang.dev/">Packages</a> ·
  <a href="docs/specs/README.md">Specs</a> ·
  <a href="docs/plans/README.md">Plans</a> ·
  <a href="https://github.com/Nimblesite/osprey">Osprey language</a>
</p>

<h2>What this is</h2>

<p><b>Python's AI libraries, compiled.</b> Each package here is a port of a well-known Python package. It is written in <a href="https://www.ospreylang.dev/docs/flavors/#python-flavor">Osprey's Python flavor</a> and compiled to native code, so it needs no CPython at run time. The real package is the test oracle: every expected value in a suite was computed by the original, and each suite passes under both of Osprey's memory managers, GC and ARC. Two language models run on these packages, GPT-2 and Qwen3.8-27B, and the same model code runs on the CPU, Metal or OpenCL.</p>

<table>
  <tr>
    <td width="33%" valign="top"><b>🔬 Checked against the original</b><br>Over 10,000 assertions compare each port with the real package, at the version its README names.</td>
    <td width="33%" valign="top"><b>🖥️ One body, any device</b><br>An algebraic effect decides where the arithmetic runs. The model never names a device.</td>
    <td width="33%" valign="top"><b>📜 Credit kept</b><br>Each package names its original project, licence and authors, and keeps every notice it needs.</td>
  </tr>
</table>

<h2>Packages</h2>

<table>
  <tr><th>Package</th><th>Port of</th><th>Covers</th></tr>
  <tr><td><a href="src/osprey/packages/numpy">numpy</a></td><td><a href="https://github.com/numpy/numpy">NumPy</a></td><td>ndarray, broadcasting, reductions, linalg, on the host or the GPU</td></tr>
  <tr><td><a href="src/osprey/packages/torch">torch</a></td><td><a href="https://github.com/pytorch/pytorch">PyTorch</a></td><td>Autograd tape, optimizers, learning-rate schedulers</td></tr>
  <tr><td><a href="src/osprey/packages/transformers">transformers</a></td><td><a href="https://github.com/huggingface/transformers">Transformers</a></td><td>The generation layer: logits processors, sampling, stopping, <code>generate</code></td></tr>
  <tr><td><a href="src/osprey/packages/pydantic_ai">pydantic_ai</a></td><td><a href="https://github.com/pydantic/pydantic-ai">Pydantic AI</a></td><td>Messages, the OpenAI chat model, <code>TestModel</code>, the tool-calling agent loop</td></tr>
  <tr><td><a href="src/osprey/packages/flash_attn">flash_attn</a></td><td><a href="https://github.com/Dao-AILab/flash-attention">FlashAttention</a></td><td>Tiled online-softmax attention, masks, ALiBi, GQA</td></tr>
  <tr><td><a href="src/osprey/packages/tokenizers">tokenizers</a>, <a href="src/osprey/packages/tiktoken">tiktoken</a></td><td><a href="https://github.com/huggingface/tokenizers">tokenizers</a>, <a href="https://github.com/openai/tiktoken">tiktoken</a></td><td>WordPiece, Unigram, WordLevel; byte-level BPE</td></tr>
  <tr><td><a href="src/osprey/packages/safetensors">safetensors</a>, <a href="src/osprey/packages/gguf">gguf</a></td><td><a href="https://github.com/safetensors/safetensors">safetensors</a>, <a href="https://github.com/ggml-org/llama.cpp/tree/master/gguf-py">gguf-py</a></td><td>Model files: read, write, dequantize</td></tr>
  <tr><td><a href="src/osprey/packages/scipy">scipy</a>, <a href="src/osprey/packages/sklearn">sklearn</a>, <a href="src/osprey/packages/einops">einops</a>, <a href="src/osprey/packages/faiss">faiss</a></td><td><a href="https://github.com/scipy/scipy">SciPy</a>, <a href="https://github.com/scikit-learn/scikit-learn">scikit-learn</a>, <a href="https://github.com/arogozhnikov/einops">einops</a>, <a href="https://github.com/facebookresearch/faiss">Faiss</a></td><td>Special functions; metrics and preprocessing; tensor patterns; vector search</td></tr>
  <tr><td><a href="src/osprey/packages/micrograd">micrograd</a>, <a href="src/osprey/packages/rouge_score">rouge_score</a>, <a href="src/osprey/packages/sacrebleu">sacrebleu</a></td><td><a href="https://github.com/karpathy/micrograd">micrograd</a>, <a href="https://github.com/google-research/google-research/tree/master/rouge">rouge-score</a>, <a href="https://github.com/mjpost/sacrebleu">SacreBLEU</a></td><td>A scalar autograd engine; text evaluation metrics</td></tr>
</table>

<p>Which parts are finished is in the <a href="docs/specs/python-ports.md#catalog--port-catalog">catalog</a>; what each port leaves out is in its README. Licences and retained upstream material: <a href="src/osprey/packages/license-audit.json">license-audit.json</a>.</p>

<h2>Models and applications</h2>

<table>
  <tr><th>Path</th><th>What it is</th></tr>
  <tr><td><a href="src/osprey/examples/llms/gpt2">llms/gpt2</a></td><td>OpenAI's 124M GPT-2 in both Osprey and Python flavors, from Hugging Face's published weights: generation and one training step</td></tr>
  <tr><td><a href="src/osprey/examples/llms/qwen">llms/qwen</a></td><td>Qwen3.8-27B from a GGUF on Metal, served behind the Ollama and OpenAI routes</td></tr>
  <tr><td><a href="src/osprey/examples/python/ports">python/ports</a></td><td>Three small applications: an MLP classifier, vector search and text evaluation</td></tr>
</table>

<h2>Build and test</h2>

<p>Everything builds from this checkout with released Osprey only: the compiler at <code>scripts/osprey-version</code>, downloaded and checked against its SHA-256, and two packages from the registry. You need <code>git-lfs</code>, <code>python3</code>, <code>node</code> and <a href="https://docs.astral.sh/uv/">uv</a>, on macOS (Apple silicon) or Linux (x64).</p>

<table>
  <tr><th>Command</th><th>What it does</th></tr>
  <tr><td><code>make setup</code></td><td>Fetches the compiler and the registry packages</td></tr>
  <tr><td><code>make test</code></td><td>Every suite under GC and ARC, GPT-2's checks, the Qwen server's clients and the coverage floors. <code>ONLY="numpy"</code> runs one package</td></tr>
  <tr><td><code>make lint</code></td><td>Each project with warnings as errors, licences, links, Python, shell, workflows and duplication</td></tr>
  <tr><td><code>make gpt2 FLAVOR=python</code></td><td>Downloads GPT-2 once (550 MB) and continues <code>PROMPT</code></td></tr>
  <tr><td><code>make qwen-server</code></td><td>Downloads Qwen3.8-27B once (18 GB) and serves it on port 11435</td></tr>
  <tr><td><code>make help</code></td><td>Every target</td></tr>
</table>

<p>To work on this repository from your phone or the web, set up its Claude cloud environment once: <a href="CLOUD-SETUP.md">CLOUD-SETUP.md</a>.</p>

<p>GitHub CI runs three phases once each: lint; the tests with coverage on Linux and macOS, plus GPT-2's checkpoint parity; then the coverage gate. Packages publish to the registry only from <code>main</code>, through <a href=".github/workflows/publish-packages.yml">publish-packages.yml</a>.</p>

<h2>Where this came from</h2>

<p>These packages and models were developed in the <a href="https://github.com/Nimblesite/osprey">Osprey repository</a> and moved here with their history, so that the language's CI no longer runs them. Osprey keeps the compiler, the GPU runtime and the general packages such as <code>@osprey/testing</code> and <code>@osprey/jinja2</code>.</p>

<p>MIT, © NIMBLESITE PTY LTD, Australia. Each port also credits the project it follows; see its <code>NOTICE.md</code>.</p>
