# osprey: flavor=python
# osprey: namespace=gpt2
# osprey: module=Train
"""The backward pass of the GPT-2 124M transformer, written against the `Tensor`
effect like the forward pass in gpt2.Model.

Every gradient is a `build`, a `zip_with` or a `mat_mul`, so the handler a
program installs decides where it is computed, and each sum accumulates in the
order src/osprey/examples/llms/gpt2/reference.py uses. Where the reference mutates a list in
place, this module builds a new tensor from an index function or folds over a
range ([STAGE-BACKEND], [FLAVOR-PYTHON-GPU]).
"""
from gpt2 import Model
from gpt2.Backends import Tensor
from gpt2.Model import (
    Layer, Weights, at, total, max_f, or_stop, empty, product, transpose, plus,
    WIDTH, HEADS, HEAD_WIDTH, QKV_WIDTH, MLP_WIDTH, VOCAB_SIZE, LAYER_COUNT, POSITIONS,
    WIDTH_F, EPSILON, SCORE_SCALE, GELU_SCALE, GELU_CUBIC, q_at, k_at, v_at,
)

__all__ = [
    "LEARNING_RATE", "Grad", "NormGrad", "Head", "BlockGrad", "Step", "gelu_slope", "column_sums",
    "linear_back", "layer_norm_back", "attention_back", "block_back", "softmax_rows", "loss_head",
    "embed_back", "final_state", "train_step", "descend", "descend_all", "checksum", "layer_line", "grad_lines",
]

LEARNING_RATE: float32 = 0.0001
"""The step size of the one SGD update.

# Examples
```osprey
print(LEARNING_RATE)
```
```output
0.0001
```
"""


class Grad[B]:
    """The gradients of one `linear`: its input, weight and bias."""
    dx: B
    dw: B
    db: B


class NormGrad[B]:
    """The gradients of one `layer_norm`: its input, gain and bias."""
    dx: B
    dg: B
    db: B


class Head[B]:
    """The loss and what flows back from it: into the final state and into the
    tied embedding."""
    loss: float32
    dxf: B
    dwte: B


class BlockGrad[B]:
    """One block backward: the gradient of its input and of its twelve parameters."""
    dx: B
    grad: Layer[B]


class Back[B]:
    """Every block backward: the gradient of the embedded tokens and each
    block's gradients in layer order."""
    dx: B
    grads: list[Layer[B]]


class Embed[B]:
    """The gradients of the token and position embeddings."""
    dwte: B
    dwpe: B


class Step[B]:
    """One training step: the loss and the gradient of every parameter."""
    loss: float32
    grads: list[Layer[B]]
    dwte: B
    dwpe: B
    dlnf_g: B
    dlnf_b: B


def onehot(hit):
    return toFloat32(1.0) if hit else toFloat32(0.0)


def gelu_slope(x: float32):
    """d gelu / dx for the tanh approximation.

    # Examples
    ```osprey
    from gpt2 import Backends
    Backends.reported(Backends.strictly(lambda: print(f"{gelu_slope(toFloat32(0.0))} {gelu_slope(toFloat32(1.0))}")), "slope")
    ```
    ```output
    0.5 1.0829641
    ```
    """
    th = tanh(GELU_SCALE * (x + GELU_CUBIC * x * x * x))
    return toFloat32(0.5) * (toFloat32(1.0) + th) + toFloat32(0.5) * x * (toFloat32(1.0) - th * th) * GELU_SCALE * (toFloat32(1.0) + toFloat32(3.0) * GELU_CUBIC * x * x)


def column_sums(dy, rows, cols):
    """The sum of each of the `cols` columns of dy [rows, cols]: a bias gradient.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(lambda: print(toString(column_sums([toFloat32(1.0), toFloat32(2.0), toFloat32(3.0), toFloat32(4.0)], 2, 2))))), "columns")
    ```
    ```output
    [4.0, 6.0]
    ```
    """
    return or_stop(perform(Tensor.build(cols, lambda c: fold(range(rows), 0.0, lambda a, r: a + at(dy, r * cols + c)))), empty)


def linear_back(dy, x, rows, inner, cols, w):
    """y = x · w + b, so dx = dy · wᵀ, dw = xᵀ · dy and db sums dy's rows.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    def shown():
        g = linear_back([toFloat32(2.0)], [toFloat32(3.0), toFloat32(5.0)], 1, 2, 1, [toFloat32(7.0), toFloat32(11.0)])
        return print(f"{toString(g.dx)} {toString(g.dw)} {toString(g.db)}")
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(shown)), "linear back")
    ```
    ```output
    [14.0, 22.0] [6.0, 10.0] [2.0]
    ```
    """
    return Grad(
        dx=product(dy, transpose(w, inner, cols), rows, cols, inner),
        dw=product(transpose(x, rows, inner), dy, inner, rows, cols),
        db=column_sums(dy, rows, cols),
    )


def norm_dx(dxhat, xhat, m1, m2, variances, i):
    """Element i of LayerNorm's input gradient from the normalised rows and their two row means."""
    r = i // WIDTH
    return (at(dxhat, i) - at(m1, r) - at(xhat, i) * at(m2, r)) / sqrt(at(variances, r) + EPSILON)


def layer_norm_back(dy, x, t, g):
    """LayerNorm backward over x [t, width] with gain g: the normalised rows are
    recomputed from x exactly as the forward pass did.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    def ramp():
        return or_stop(perform(Tensor.build(WIDTH, lambda i: toFloat32(i % 7))), empty)
    def ones():
        return or_stop(perform(Tensor.build(WIDTH, lambda i: toFloat32(i * 0 + 1))), empty)
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(lambda: print(total(layer_norm_back(ones(), ramp(), 1, ones()).db)))), "norm back")
    ```
    ```output
    768.0
    ```
    """
    means = Model.row_means(x, t)
    variances = Model.row_variances(x, t, means)
    xhat = or_stop(perform(Tensor.build(t * WIDTH, lambda i: (at(x, i) - at(means, i // WIDTH)) / sqrt(at(variances, i // WIDTH) + EPSILON))), empty)
    dxhat = or_stop(perform(Tensor.build(t * WIDTH, lambda i: at(dy, i) * at(g, i % WIDTH))), empty)
    m1 = or_stop(perform(Tensor.build(t, lambda r: Model.sum_range(dxhat, r * WIDTH, WIDTH) / WIDTH_F)), empty)
    m2 = or_stop(perform(Tensor.build(t, lambda r: fold(range(WIDTH), 0.0, lambda a, c: a + at(dxhat, r * WIDTH + c) * at(xhat, r * WIDTH + c)) / WIDTH_F)), empty)
    return NormGrad(
        dx=or_stop(perform(Tensor.build(t * WIDTH, lambda i: norm_dx(dxhat, xhat, m1, m2, variances, i))), empty),
        dg=or_stop(perform(Tensor.build(WIDTH, lambda c: fold(range(t), 0.0, lambda a, r: a + at(dy, r * WIDTH + c) * at(xhat, r * WIDTH + c)))), empty),
        db=column_sums(dy, t, WIDTH),
    )


def d_prob(dout, qkv, h, r, c):
    return fold(range(HEAD_WIDTH), 0.0, lambda a, d: a + at(dout, r * WIDTH + h * HEAD_WIDTH + d) * v_at(qkv, c, h, d))


def d_query(ds, qkv, t, r, h, d):
    return fold(range(r + 1), 0.0, lambda a, c: a + at(ds, (h * t + r) * t + c) * k_at(qkv, c, h, d)) * SCORE_SCALE


def d_key(ds, qkv, t, c, h, d):
    return fold(range(c, t), 0.0, lambda a, r: a + at(ds, (h * t + r) * t + c) * q_at(qkv, r, h, d)) * SCORE_SCALE


def d_value(probs, dout, t, c, h, d):
    return fold(range(c, t), 0.0, lambda a, r: a + at(probs, (h * t + r) * t + c) * at(dout, r * WIDTH + h * HEAD_WIDTH + d))


def d_prob_at(dout, qkv, t, i):
    """Element i of the probability gradient [heads, t, t]: zero above the diagonal."""
    h = i // (t * t)
    r = i % (t * t) // t
    c = i % t
    return d_prob(dout, qkv, h, r, c) if c <= r else toFloat32(0.0)


def dqkv_at(ds, probs, dout, qkv, t, i):
    """Element i of dqkv [t, 2304]: a query, key or value column of one head."""
    r = i // QKV_WIDTH
    col = i % QKV_WIDTH
    h = col % WIDTH // HEAD_WIDTH
    d = col % HEAD_WIDTH
    if col < WIDTH:
        return d_query(ds, qkv, t, r, h, d)
    else:
        return d_key(ds, qkv, t, r, h, d) if col < 2 * WIDTH else d_value(probs, dout, t, r, h, d)


def attention_back(dout, probs, qkv, t):
    """dout [t, width] back through causal attention, as dqkv [t, 2304]: the
    softmax Jacobian per row, then the query, key and value columns of each head.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    def ramp(n):
        return or_stop(perform(Tensor.build(n, lambda i: toFloat32(i % 7))), empty)
    def shown():
        attn = Model.attention(ramp(QKV_WIDTH), 1)
        return print(Model.size(attention_back(ramp(WIDTH), attn.probs, ramp(QKV_WIDTH), 1)))
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(shown)), "attention back")
    ```
    ```output
    2304
    ```
    """
    dp = or_stop(perform(Tensor.build(HEADS * t * t, lambda i: d_prob_at(dout, qkv, t, i))), empty)
    dots = or_stop(perform(Tensor.build(HEADS * t, lambda row: fold(range(row % t + 1), 0.0, lambda a, c: a + at(dp, row * t + c) * at(probs, row * t + c)))), empty)
    ds = or_stop(perform(Tensor.build(HEADS * t * t, lambda i: at(probs, i) * (at(dp, i) - at(dots, i // t)))), empty)
    return or_stop(perform(Tensor.build(t * QKV_WIDTH, lambda i: dqkv_at(ds, probs, dout, qkv, t, i))), empty)


def block_back(dy, acts, t, l):
    """One block backward: dy is the gradient of the block's output y.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    def nothing():
        e = empty()
        return Model.Acts(x=e, h1=e, qkv=e, probs=e, a=e, x2=e, h2=e, f=e, u=e, y=e)
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(lambda: print(Model.size(block_back(empty(), nothing(), 1, Model.empty_layer()).dx)))), "block back")
    ```
    ```output
    block back stopped: gpuMatMul: left operand: has 0 elements, the stated shape needs 768
    ```
    """
    out = linear_back(dy, acts.u, t, MLP_WIDTH, WIDTH, l.out_w)
    gate = or_stop(perform(Tensor.zip_with(out.dx, acts.f, lambda g, x: g * gelu_slope(x))), empty)
    fc = linear_back(gate, acts.h2, t, WIDTH, MLP_WIDTH, l.fc_w)
    ln2 = layer_norm_back(fc.dx, acts.x2, t, l.ln2_g)
    dx2 = plus(dy, ln2.dx)
    proj = linear_back(dx2, acts.a, t, WIDTH, WIDTH, l.proj_w)
    qkv = linear_back(attention_back(proj.dx, acts.probs, acts.qkv, t), acts.h1, t, WIDTH, QKV_WIDTH, l.qkv_w)
    ln1 = layer_norm_back(qkv.dx, acts.x, t, l.ln1_g)
    return BlockGrad(
        dx=plus(dx2, ln1.dx),
        grad=Layer(
            ln1_g=ln1.dg, ln1_b=ln1.db, qkv_w=qkv.dw, qkv_b=qkv.db, proj_w=proj.dw, proj_b=proj.db,
            ln2_g=ln2.dg, ln2_b=ln2.db, fc_w=fc.dw, fc_b=fc.db, out_w=out.dw, out_b=out.db,
        ),
    )


def empty_acts():
    e = empty()
    return Model.Acts(x=e, h1=e, qkv=e, probs=e, a=e, x2=e, h2=e, f=e, u=e, y=e)


def backward(w, trace, dy, i, t, acc):
    """Blocks i down to 0, collecting each block's gradients in layer order."""
    if i < 0:
        return Back(dx=dy, grads=acc)
    else:
        b = block_back(dy, unwrap_or(listGet(trace.acts, i), empty_acts()), t, Model.layer(w, i))
        return backward(w, trace, b.dx, i - 1, t, listPrepend(acc, b.grad))


def softmax_rows(logits, t, cols):
    """Row-wise softmax of logits [t, cols].

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(lambda: print(toString(softmax_rows([toFloat32(1.0), toFloat32(1.0), toFloat32(3.0), toFloat32(3.0)], 2, 2))))), "softmax")
    ```
    ```output
    [0.5, 0.5, 0.5, 0.5]
    ```
    """
    peaks = or_stop(perform(Tensor.build(t, lambda r: fold(range(1, cols), at(logits, r * cols), lambda a, v: max_f(a, at(logits, r * cols + v))))), empty)
    weights = or_stop(perform(Tensor.build(t * cols, lambda i: exp(at(logits, i) - at(peaks, i // cols)))), empty)
    sums = or_stop(perform(Tensor.build(t, lambda r: Model.sum_range(weights, r * cols, cols))), empty)
    return or_stop(perform(Tensor.build(t * cols, lambda i: at(weights, i) / at(sums, i // cols))), empty)


def id_tensor(ids):
    """The token ids as a tensor, so a kernel reads them where it reads every
    other operand; an id below 2^24 is exact as a float32."""
    return or_stop(perform(Tensor.from_list(toList(map(range(len(ids)), lambda i: toFloat32(unwrap_or(listGet(ids, i), 0)))))), empty)


def dlogit_at(probs, ids_t, t, count, cols, i):
    """Element i of the logit gradient [t, cols]; the last position predicts nothing."""
    r = i // cols
    return toFloat32(0.0) if r == t - 1 else (at(probs, i) - onehot(toFloat32(i % cols) == at(ids_t, r + 1))) / count


def target_prob(probs, ids_t, cols, r):
    """The probability row r gives its target, picked by the one-hot compare the
    logit gradient uses: every other term is an exact 0.0, so the sum is that
    probability itself."""
    return fold(range(cols), 0.0, lambda a, v: a + at(probs, r * cols + v) * onehot(toFloat32(v) == at(ids_t, r + 1)))


def mean_loss(probs, ids_t, t, count, cols):
    """The mean of `0.0 - ln p0 - ln p1 …` over the first t - 1 positions, as a
    one-element tensor, so the final negation and division run where the handler
    runs every other operation."""
    return or_stop(perform(Tensor.build(1, lambda i: (toFloat32(0.0) - fold(range(i, t - 1), 0.0, lambda a, r: a + ln(target_prob(probs, ids_t, cols, r)))) / count)), empty)


def loss_head(wte, wte_t, xf, ids, t, cols):
    """Mean next-token cross-entropy over the first t - 1 positions of xf [t, width]
    under the tied embedding wte [cols, width], and its gradient into xf and into
    that embedding.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    def table():
        return or_stop(perform(Tensor.build(2 * WIDTH, lambda i: toFloat32(0.0) * toFloat32(i))), empty)
    def shown():
        head = loss_head(table(), transpose(table(), 2, WIDTH), table(), [0, 1], 2, 2)
        return print(f"{head.loss} {Model.size(head.dxf)} {Model.size(head.dwte)}")
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(shown)), "loss")
    ```
    ```output
    0.6931472 1536 1536
    ```
    """
    probs = softmax_rows(product(xf, wte_t, t, WIDTH, cols), t, cols)
    count = toFloat32(t - 1)
    ids_t = id_tensor(ids)
    dlogits = or_stop(perform(Tensor.build(t * cols, lambda i: dlogit_at(probs, ids_t, t, count, cols, i))), empty)
    return Head(
        loss=at(mean_loss(probs, ids_t, t, count, cols), 0),
        dxf=product(dlogits, wte, t, cols, WIDTH),
        dwte=product(transpose(dlogits, t, cols), xf, cols, t, WIDTH),
    )


def dwte_at(dx0, dwte_out, ids_t, t, i):
    """Element i of the token embedding gradient: the output projection's share
    plus the row of dx0 at every position holding this token."""
    return fold(range(t), at(dwte_out, i), lambda a, r: a + at(dx0, r * WIDTH + i % WIDTH) if at(ids_t, r) == toFloat32(i // WIDTH) else a)


def embed_back(dx0, dwte_out, ids, t, cols, positions):
    """The gradients of the token embedding [cols, width] and of the position
    embedding [positions, width]: dx0 [t, width] itself for the positions used.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    def ones(n):
        return or_stop(perform(Tensor.build(n, lambda i: toFloat32(i * 0 + 1))), empty)
    def shown():
        emb = embed_back(ones(2 * WIDTH), ones(3 * WIDTH), [2, 2], 2, 3, 4)
        return print(f"{at(emb.dwte, 0)} {at(emb.dwte, 2 * WIDTH)} {at(emb.dwpe, WIDTH)} {at(emb.dwpe, 2 * WIDTH)}")
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(shown)), "embed back")
    ```
    ```output
    1.0 3.0 1.0 0.0
    ```
    """
    ids_t = id_tensor(ids)
    return Embed(
        dwte=or_stop(perform(Tensor.build(cols * WIDTH, lambda i: dwte_at(dx0, dwte_out, ids_t, t, i))), empty),
        dwpe=or_stop(perform(Tensor.build(positions * WIDTH, lambda i: at(dx0, i) if i // WIDTH < t else toFloat32(0.0))), empty),
    )


def final_state(w, ids, t):
    """The last block's output through the final LayerNorm, [t, width]."""
    return Model.layer_norm(Model.forward(w, ids, t).x, t, w.lnf_g, w.lnf_b)


def train_step(w, ids, t):
    """The loss of `ids` and the gradient of every parameter of `w`."""
    trace = Model.forward(w, ids, t)
    head = loss_head(w.wte, w.wte_t, Model.layer_norm(trace.x, t, w.lnf_g, w.lnf_b), ids, t, VOCAB_SIZE)
    lnf = layer_norm_back(head.dxf, trace.x, t, w.lnf_g)
    back = backward(w, trace, lnf.dx, LAYER_COUNT - 1, t, [])
    emb = embed_back(back.dx, head.dwte, ids, t, VOCAB_SIZE, POSITIONS)
    return Step(loss=head.loss, grads=back.grads, dwte=emb.dwte, dwpe=emb.dwpe, dlnf_g=lnf.dg, dlnf_b=lnf.db)


def stepped_down(a, d: float32):
    return a - LEARNING_RATE * d


def descend(p, g):
    """One SGD step of parameter `p` along its gradient `g`.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(lambda: print(toString(descend([toFloat32(1.0)], [toFloat32(10000.0)]))))), "descend")
    ```
    ```output
    [0.0]
    ```
    """
    return or_stop(perform(Tensor.zip_with(p, g, stepped_down)), empty)


def descend_layer(l, g):
    return Layer(
        ln1_g=descend(l.ln1_g, g.ln1_g), ln1_b=descend(l.ln1_b, g.ln1_b), qkv_w=descend(l.qkv_w, g.qkv_w), qkv_b=descend(l.qkv_b, g.qkv_b),
        proj_w=descend(l.proj_w, g.proj_w), proj_b=descend(l.proj_b, g.proj_b), ln2_g=descend(l.ln2_g, g.ln2_g), ln2_b=descend(l.ln2_b, g.ln2_b),
        fc_w=descend(l.fc_w, g.fc_w), fc_b=descend(l.fc_b, g.fc_b), out_w=descend(l.out_w, g.out_w), out_b=descend(l.out_b, g.out_b),
    )


def descend_all(w, s):
    """One SGD step over every parameter of `w` along the gradients in `s`."""
    wte = descend(w.wte, s.dwte)
    return Weights(
        wte=wte, wte_t=transpose(wte, VOCAB_SIZE, WIDTH), wpe=descend(w.wpe, s.dwpe),
        lnf_g=descend(w.lnf_g, s.dlnf_g), lnf_b=descend(w.lnf_b, s.dlnf_b),
        blocks=fold(range(LAYER_COUNT), [], lambda acc, i: listAppend(acc, descend_layer(Model.layer(w, i), unwrap_or(listGet(s.grads, i), Model.empty_layer())))),
    )


def row_total(g, cols, r):
    return fold(range(cols), 0.0, lambda a, c: a + at(g, r * cols + c))


def checksum(g, rows, cols):
    """The checksum of a matrix gradient: each row summed in order, then the rows
    summed, the same two-level sum under either handler.

    # Examples
    ```osprey
    from gpt2 import Backends, Cpu
    Backends.reported(Backends.strictly(lambda: Cpu.on_lists(lambda: print(checksum([toFloat32(1.0), toFloat32(2.0), toFloat32(3.0), toFloat32(4.0)], 2, 2)))), "checksum")
    ```
    ```output
    10.0
    ```
    """
    return total(or_stop(perform(Tensor.build(rows, lambda r: row_total(g, cols, r))), empty))


def layer_line(g):
    """One block's twelve gradient sums, in checkpoint tensor order."""
    return f"{total(g.ln1_g)} {total(g.ln1_b)} {checksum(g.qkv_w, WIDTH, QKV_WIDTH)} {total(g.qkv_b)} {checksum(g.proj_w, WIDTH, WIDTH)} {total(g.proj_b)} {total(g.ln2_g)} {total(g.ln2_b)} {checksum(g.fc_w, WIDTH, MLP_WIDTH)} {total(g.fc_b)} {checksum(g.out_w, MLP_WIDTH, WIDTH)} {total(g.out_b)}"


def grad_lines(grads, i):
    """A line of gradient sums for every block from `i` on."""
    return "" if i == LAYER_COUNT else f"\nh.{i} {layer_line(unwrap_or(listGet(grads, i), Model.empty_layer()))}" + grad_lines(grads, i + 1)
