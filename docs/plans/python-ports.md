# Python ports and GPT-2

Contract: [Python-flavor package ports](../specs/python-ports.md). The Qwen work is in [the local coding model plan](local-coding-model.md).

## Packages

- [ ] [PORT-CATALOG] Finish the packages marked in progress: `numpy`, `torch`, `tiktoken`, `einops`, `safetensors`, `gguf`, `scipy`. Check: each supported API has its upstream test families mapped to assertions ([PORT-UPSTREAM-TEST-PARITY]), then the catalog row says shipped.
- [ ] [PORT-DEVICE] Run `transformers`' suite with `OSPREY_GPU=metal` as a required check. It needs a GPU runner, an owner's spend decision; until then run it on a Mac.
- [ ] `src/osprey/packages/numpy/src/ndarray.py`: `np.min` and `np.max` stay as shadowing module members; their element reductions (`MAX_OP` and `MIN_OP`) use the builtins.
- [ ] `@osprey/peft` (LoRA adapters) and `@osprey/bitsandbytes` (int8 absmax, 4-bit NF4): planned, no source yet.
- [ ] Publish from here: the registry binds these packages to `Nimblesite/osprey`, and its owner must rebind them to `Nimblesite/osprey-ai` first.

## GPT-2 — [FLAVOR-PYTHON-GPU]

- [ ] Tiny-tensor edge checks in `scripts/gpt2_oracle.py`: ordered reductions, final projection, first-index tie, EOS, malformed tensor and shape errors, empty and overlong prompts, zero and negative token counts, one-token prompt, context exhaustion, unavailable devices. Check: they run without the checkpoint in `make test`.
- [ ] Port `linear_back`, `layer_norm_back`, `gelu_slope`, `attention_back`, `block_back`, loss and backprop, embedding gradients, checksums and one SGD update from `gpt2/reference.py` into `gpt2/python/train.py`, with mutation written as immutable buffers and folds. Check: tiny gradients match finite differences, a real 124M step matches the reference's losses and all 148 gradient sums, and `make gpt2-train` keeps rejecting `FLAVOR=python` until then.
- [ ] [FLAVOR-PYTHON-VERIFICATION] Measure generation with the same KV-cache mode, checkpoint, prompts, options, loading and precision on both sides: cold and warm timings, repeated samples, device and CPU details, failures, recorded in `gpt2/python/README.md`. No speedup inference.
- [ ] Half B: unchanged GPT-2 source against a native reference on the same GPU at matching precision within 2×, with CUDA as the NVIDIA comparison only; record completed device commands and prove execution without CUDA on a non-NVIDIA GPU.
- [ ] A Python-hosted GPT-2 example over osprey's interop bridge: Python owns the checkpoint, Osprey a checked native calculation, `reference.py` unchanged. Check: generation runs through Python calling native Osprey, and native policy calls back.
- [ ] A `build2`/`get2` pair with declared shapes in the `Tensor<B>` effect, once osprey has rank-2 index spaces.

## Build

- [ ] Test on Linux and macOS in CI today; add Windows once the compiler's Windows archive is pinned in `scripts/osprey-version.sha256`.
- [ ] Bump `scripts/osprey-version` with each osprey release and rerun everything.
