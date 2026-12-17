"""The programs scripts/gpt2.py runs over GPT-2's modules: one `square` per flavor, then each failure the model must report."""

SQUARE_OSP = """import gpt2::Backends
import gpt2::Model
import gpt2::@MODULE@
fn square() = {
    let w = Model::loaded("@FIXTURE@", "w")
    let p = Model::product(w, w, 2, 2, 2)
    print("${perform Backends::Tensor.device()} ${perform Backends::Tensor.get(p, 0)} ${perform Backends::Tensor.get(p, 3)}")
}
fn main() = match Backends::strictly(fn() => @MODULE@::@HANDLER@(square)) {
    Success { value } => value
    Error { message: message } => print(message)
}
"""

SQUARE_PY = """# osprey: flavor=python
from gpt2 import Backends, Model, @MODULE@
from gpt2.Backends import Tensor


def square():
    w = Model.loaded("@FIXTURE@", "w")
    p = Model.product(w, w, 2, 2, 2)
    device = perform(Tensor.device())
    first = perform(Tensor.get(p, 0))
    last = perform(Tensor.get(p, 3))
    return print(f"{device} {first} {last}")


def main():
    match Backends.strictly(lambda: @MODULE@.@HANDLER@(square)):
        case Success(value=value):
            return value
        case Error(message=message):
            return print(message)
"""

MAXIMUM = """import gpt2::Backends
import gpt2::Gpu
import gpt2::Model
fn work() = {
    let values = Model::orStop(perform Backends::Tensor.fromList([toFloat32(-108.95427), toFloat32(1.25), toFloat32(-3.5)]), Model::empty)
    let maximum = Model::peak(values)
    let found = Model::indexOf(values, maximum)
    print("${maximum} ${found}")
}
fn main() = match Backends::strictly(fn() => Gpu::onGpu(work)) {
    Success { value } => value
    Error { message: message } => print(message)
}
"""

FAILED_DISPATCH = """import gpt2::Backends
import gpt2::Model
import gpt2::Gpu
fn runProduct() = match toGpu([toFloat32(1.0)]) {
    Success { value } => print(gpuLength(Model::product(value, value, 1, 1, 1)))
    Error { message: message } => print("fixture upload failed: ${message}")
}
fn main() = match Backends::strictly(fn() => Gpu::onGpu(runProduct)) {
    Success { value } => value
    Error { message: message } => print(message)
}
"""

ARITHMETIC_FAULTS = """import gpt2::Backends
fn quotient(d) = 10 % d
fn ratio(d) = 3.0 / d
fn grow(n) = n * 4611686018427387904
fn report(outcome) = match outcome {
    Success { value } => "value ${value}"
    Error { message: message } => "fault: ${message}"
}
fn main() = {
    let small = report(Backends::strictly(fn() => quotient(listLength([1, 2, 3]))))
    let remainder = report(Backends::strictly(fn() => quotient(listLength([]))))
    let division = report(Backends::strictly(fn() => ratio(toFloat(listLength([])))))
    let overflow = report(Backends::strictly(fn() => grow(listLength([1, 2, 3]))))
    print("${small}\\n${remainder}\\n${division}\\n${overflow}")
}
"""
ARITHMETIC_REPORT = "value 1\nfault: remainder by zero\nfault: division by zero\nfault: integer overflow\n"
