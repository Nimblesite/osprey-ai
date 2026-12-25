# osprey: flavor=python
"""One training step of the trained GPT-2 model, in the Python flavor.

`make gpt2-train FLAVOR=python PROMPT="..."` runs this project: the next-token
cross-entropy of the prompt, the gradient of every parameter through the twelve
blocks, one SGD step, and the loss again. Two lines of stdin: the prompt, and
the interpretation to run under: `gpu` for the GPU surface (its products on the
device `OSPREY_GPU` selects) or `lists` for plain host lists. The backward pass
lives in ../train.py; src/osprey/examples/llms/gpt2/reference.py prints the same loss and
gradient sums from the same accumulation order.
"""
from gpt2 import Backends, Model, Tokenizer, Train
from gpt2.Model import WIDTH, VOCAB_SIZE, POSITIONS

DEFAULT_PROMPT = "The capital of France is"


def run(prompt):
    """Load, tokenize, take the step and print, under whichever interpretation the
    caller installed."""
    bpe = Tokenizer.load_bpe(Model.WEIGHTS_DIR + "/merges.txt")
    w = Model.load_weights()
    ids = Tokenizer.encode(bpe, prompt)
    t = len(ids)
    print(f"gpt2 (124M) on {Model.device()} — one training step over {t} tokens, learning rate {Train.LEARNING_RATE}\nprompt: {prompt}\ntokens:{Tokenizer.ids_text(ids)}")
    s = Train.train_step(w, ids, t)
    print(f"loss {s.loss}\ngrad wte {Train.checksum(s.dwte, VOCAB_SIZE, WIDTH)} wpe {Train.checksum(s.dwpe, POSITIONS, WIDTH)} ln_f {Model.total(s.dlnf_g)} {Model.total(s.dlnf_b)}{Train.grad_lines(s.grads, 0)}")
    stepped = Train.descend_all(w, s)
    print(f"loss after one step {Train.loss_head(stepped.wte, stepped.wte_t, Train.final_state(stepped, ids, t), ids, t, VOCAB_SIZE).loss}")


def read_line():
    match input():
        case Some(value=s):
            return s
        case None:
            return ""


def main():
    prompt_line = read_line()
    prompt = DEFAULT_PROMPT if prompt_line == "" else prompt_line
    backend = read_line()
    return Backends.reported(Backends.strictly(lambda: Backends.under(backend, lambda: run(prompt))), "training")
