# Osprey AI builds from this checkout alone, with released tools only: the compiler at scripts/osprey-version and the
# registry packages scripts/packages/osprey.lock pins. `make help` lists the targets; the rarely used ones start with `_`.
SHELL := bash
.DEFAULT_GOAL := help
COMPILER = $(shell scripts/osprey-compiler.sh)
GPT2 := src/osprey/examples/llms/gpt2
QWEN := src/osprey/examples/llms/qwen
CLIENTS = uvx --quiet --python 3.12 --with-requirements scripts/qwen-clients.txt
PROMPT ?= The capital of France is
TOKENS ?= 20
BACKEND ?= gpu
GPU ?= auto
FLAVOR ?= default
QWEN_PORT ?= 11435
LANES ?= gc arc

.PHONY: help setup lint test ci gpt2 gpt2-train qwen-pull qwen-server qwen-client qwen-pydantic clean \
	_weights _gpt2-parity _qwen-clients _qwen-metal _qwen-real _qwen-pull-test _oracle _coverage

## help: List the targets.
help:
	@grep -hE '^## ' Makefile | sed 's/^## //'

## setup: Fetch the released compiler and the two registry packages the suites use. Needs git-lfs, python3, node and uv.
setup:
	git lfs install --local --skip-repo
	git lfs pull
	scripts/osprey-packages.sh
	$(COMPILER) --version

## lint: Every check but the tests: each project with warnings as errors, licences, links, shell, Python, workflows, duplication.
lint: setup
	scripts/lint.sh $(COMPILER)

## test: Every suite under GC and ARC, then the coverage floors. ONLY="numpy torch" runs just those packages.
test: setup
	python3 scripts/test.py --compiler $(COMPILER) $(if $(ONLY),--only $(ONLY))
ifndef ONLY
	python3 scripts/gpt2.py --compiler $(COMPILER)
	$(MAKE) _qwen-pull-test _qwen-clients _coverage
endif

## ci: What GitHub requires: lint, then every test and the checkpoint parity.
ci: lint test _gpt2-parity

## gpt2: Generate text with GPT-2. FLAVOR=default|python PROMPT="..." TOKENS=20 BACKEND=gpu|lists GPU=auto|metal|opencl|host
gpt2: _weights
	@case "$(FLAVOR)" in default|python) ;; *) echo "gpt2 FLAVOR must be default or python" >&2; exit 1 ;; esac
	@printf '%s\n%s\n%s\n' "$(PROMPT)" "$(TOKENS)" "$(BACKEND)" | OSPREY_GPU=$(GPU) $(COMPILER) $(GPT2)/$(if $(filter python,$(FLAVOR)),python/)generate --run --memory=arc

## gpt2-train: One GPT-2 training step on PROMPT: loss, gradients, SGD, loss again. FLAVOR=default|python BACKEND=gpu|lists
gpt2-train: _weights
	@case "$(FLAVOR)" in default|python) ;; *) echo "gpt2-train FLAVOR must be default or python" >&2; exit 1 ;; esac
	@printf '%s\n%s\n' "$(PROMPT)" "$(BACKEND)" | OSPREY_GPU=$(GPU) $(COMPILER) $(GPT2)/$(if $(filter python,$(FLAVOR)),python/)train --run --memory=arc

## qwen-pull: Download the Qwen3.8-27B GGUF (about 18 GB) into ~/.cache/osprey-llm/gguf, resumable and checksummed. QWEN_QUANT=UD-Q4_K_XL|UD-Q5_K_M|UD-IQ3_XXS
qwen-pull:
	sh $(QWEN)/pull.sh

## qwen-server: Serve Qwen3.8-27B on Metal at QWEN_PORT (11435) over the Ollama and OpenAI routes.
qwen-server: setup
	mkdir -p target/llms/qwen-server
	$(COMPILER) $(QWEN)/server --compile --memory=arc -o target/llms/qwen-server/server-arc
	GGUF=$$(sh $(QWEN)/pull.sh) && printf '%s\n%s\n' "$(QWEN_PORT)" "$$GGUF" | OSPREY_GPU=metal target/llms/qwen-server/server-arc

## qwen-client: Chat with the running qwen-server through the ollama command.
qwen-client:
	OLLAMA_HOST=127.0.0.1:$(QWEN_PORT) ollama run qwen3.8:27b

## qwen-pydantic: Local only: Pydantic AI writes code on the real Qwen, which then judges it. Holds the GPU for up to 900 s.
qwen-pydantic:
	$(MAKE) _qwen-real LANES=pydantic

## clean: Delete everything the build writes.
clean:
	rm -rf target src/osprey/packages/jinja2 src/osprey/packages/testing src/osprey/packages/.lock

## _gpt2-parity: Both GPT-2 generators print the same bytes from the published checkpoint (about 550 MB).
_gpt2-parity: setup _weights
	python3 scripts/gpt2.py --compiler $(COMPILER) --weights

## _qwen-clients: The real ollama and openai clients against the server's fixture table, under LANES (gc arc).
_qwen-clients: setup
	OSPREY_COMPILER=$(COMPILER) $(CLIENTS) python -I $(QWEN)/server/tests/clients.cpython $(LANES)

## _qwen-real: The same clients against the real weights on Metal. LANES=real|pydantic
_qwen-real: LANES := real
_qwen-real: setup
	GGUF=$$(sh $(QWEN)/pull.sh) && OSPREY_QWEN_GGUF="$$GGUF" OSPREY_COMPILER=$(COMPILER) $(CLIENTS) python -I $(QWEN)/server/tests/clients.cpython $(LANES)

## _qwen-metal: The Qwen model suite on Metal; fails unless a dispatch completed there.
_qwen-metal: setup
	python3 scripts/test.py --compiler $(COMPILER) --only qwen --device metal

## _qwen-pull-test: The GGUF download against a local server: fresh, resumed, corrupt, present and missing files.
_qwen-pull-test:
	sh $(QWEN)/pull_test.sh

## _oracle: Recompute PACKAGE's expected values from the real CPython package, in a throwaway environment its oracle pins. ORACLE_WITH="numpy==2.5.4"
_oracle:
	@test -n "$(PACKAGE)" -a -n "$(ORACLE_WITH)" || { echo 'usage: make _oracle PACKAGE=numpy ORACLE_WITH="numpy==2.5.4"' >&2; exit 2; }
	uvx --python 3.12 $(foreach package,$(ORACLE_WITH),--with '$(package)') python -I scripts/oracle/oracle.cpython $(PACKAGE)

## _coverage: Hold the coverage the last `make test` recorded to scripts/coverage-thresholds.json.
_coverage:
	python3 scripts/coverage.py

## _weights: The published GPT-2 checkpoint, downloaded once into the gitignored weights folder.
_weights: $(GPT2)/weights/model.safetensors $(GPT2)/weights/merges.txt

$(GPT2)/weights/%:
	@mkdir -p $(GPT2)/weights
	curl -fsSL --retry 8 --retry-max-time 480 -o $@.part https://huggingface.co/openai-community/gpt2/resolve/main/$* && mv $@.part $@
