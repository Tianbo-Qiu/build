+++
title = 'Autograd'
date = '2026-12-06T04:06:48Z'
weight = 3
+++

Autograd is the part of a {{< term deep-learning-framework >}} that computes {{< term gradient "gradients" >}} automatically. A gradient says how much a result, such as a model's {{< term loss >}}, changes as each input changes. The forward pass computes the loss and records how; the backward pass reads the record in reverse to find each weight's gradient. It is [backpropagation]({{< ref "/ai/deep-learning/backpropagation" >}}) done by the framework: that note works the same steps by hand.

Training needs those gradients. A model's weights usually start as random numbers, and a loss function scores the model's outputs with one number that is lower when they are better. Each training step moves every weight in the direction that lowers the loss, and the gradient gives that direction. Without autograd, someone works out the derivatives by hand and codes them for each model. Or they estimate them by nudging one weight at a time and running the model again, which takes one extra run per weight.

Autograd has four parts:

- The forward pass: the code that computes the loss. It records each operation on a tensor that requires gradients.
- The {{< term computation-graph >}}: that record, one node per operation, linked to the nodes of its inputs.
- The backward pass: `loss.backward()` walks the graph from the loss back to the weights, applying the {{< term chain-rule >}}.
- Gradients: the result, added to each weight's `.grad`, which an optimizer uses to change the weight.

![The computation graph of loss = (w × x + b − y)², with w = 2, x = 3, b = 1, and y = 10. Forward, left to right: p = w × x is 6 (MulBackward0), z = p + b is 7 (AddBackward0), d = z − y is −3 (SubBackward0), and loss = d² is 9 (PowBackward0). Backward, right to left, in blue: the derivative of the loss is 1 at loss, −6 at d, z, and p, so b.grad is −6 and w.grad is −18. x and y get no gradient.](graph.svg)

## Key ideas

Recording, in the forward pass:

- Tensor: an array of numbers, the values a model computes with. Weights, inputs, and the loss are all tensors.
- `requires_grad`: the flag that turns recording on for a tensor. It is set on the weights, and any result computed from such a tensor has it too.
- Computation graph: the record of how the loss was computed, a {{< term dag "directed acyclic graph" >}} with one node per recorded operation. PyTorch builds a new one on every forward pass.
- Node, or `grad_fn`: one recorded operation, such as `MulBackward0`, stored in the tensor it produced. It knows its operation's derivative and keeps the values that derivative needs.
- Leaf: a tensor the program created directly, not by an operation, such as a weight. The backward pass ends at the leaves.
- Root: the result the backward pass starts from, usually the loss.

Computing gradients, in the backward pass:

- Derivative: how fast the loss changes as one value changes. A derivative of −18 means raising the value by a small amount ε changes the loss by about −18ε.
- Gradient: the derivatives of the loss with respect to every weight. Each one's sign says which way to move its weight.
- Local derivative: how one operation's result changes with one of its inputs, such as x for w × x with respect to w.
- Chain rule: the rule for passing a derivative back through one operation. Multiply the derivative that reached the operation's result by the local derivative. When a value is used more than once, the derivatives from each use are added.
- `.grad`: where the backward pass adds each leaf's gradient. Because it adds rather than replaces, it is cleared before each backward pass.
- Reverse-mode automatic differentiation: the method autograd implements. One backward pass gives the derivative of one output, the loss, with respect to every input.

Using gradients, in the update:

- {{< term gradient-descent "Gradient descent" >}}: moving each weight a small step against its derivative, to w − η × ∂loss/∂w.
- Learning rate: η, the size of that step.
- Optimizer: an object that makes the update for a list of weights, such as `torch.optim.SGD`.
- `torch.no_grad()`: a block in which nothing is recorded, used for the update and for running a trained model.

## The example

The example is a model with two weights, w and b, that predicts y from x as w × x + b. It is trained on one data point, x = 3 and y = 10, and its loss is the squared error, (w × x + b − y)². Each step of the computation is its own line, so each result has a name:

```python
import torch

w = torch.tensor(2.0, requires_grad=True)
b = torch.tensor(1.0, requires_grad=True)
x = torch.tensor(3.0)
y = torch.tensor(10.0)

p = w * x
z = p + b
d = z - y
loss = d ** 2
```

With w = 2 and b = 1, the model predicts 7, the error d is −3, and the loss is 9. The values on this page come from PyTorch 2.15.0, run with uv:

{{< parts >}}
uv run | Run a command in a Python environment that uv manages.
--with torch | Install PyTorch into that environment for this run. Without it, `import torch` fails unless PyTorch is already installed.
python graph.py | Run the program, here saved as `graph.py`.
{{< /parts >}}

## Recording the graph

An operation on a tensor that requires gradients does two things. It computes its result as usual. It also records a node for the backward pass, in the result's `grad_fn`. For example, `p = w * x` gives p the value 6 and a `grad_fn` of type `MulBackward0`.

Each node links to the nodes of its inputs, through `grad_fn.next_functions`. Following those links from loss reaches every recorded operation that led to it.

The links form a directed acyclic graph. Its root is loss. Its leaves are w and b, the tensors the program created directly. x and y were created without `requires_grad`, so the graph has no link to them, and they get no gradient. w and b each link through an `AccumulateGrad` node, which adds the gradient to their `.grad`.

## Saved values

A node also keeps the values its backward step needs. The square node keeps d, because the derivative of d² is 2d. The multiply node keeps x, because the derivative of w × x with respect to w is x. It doesn't keep w, because x needs no gradient.

These saved values stay in memory from the forward pass until the backward pass uses them. Running a model inside `torch.no_grad()`, which records no nodes, uses less memory.

## The graph is built while the code runs

PyTorch builds the graph while the forward pass runs, one node for each operation that actually executes, and builds a new graph on every pass. A Python `if` or loop that depends on the data can therefore change the graph from one pass to the next. The backward pass follows whichever operations ran.

## The backward pass

The backward pass is the chain rule, applied one node at a time from the loss back to the weights. `loss.backward()` starts at the root with 1, the derivative of the loss with respect to itself. It then visits each node in reverse order. Each node multiplies the derivative it receives by its local derivative and passes the product to its input. In the example:

| Node | Local derivative | Derivative of the loss |
|---|---|---|
| loss = d² | 2d = −6 | ∂loss/∂d = 1 × −6 = −6 |
| d = z − y | 1 for z | ∂loss/∂z = −6 × 1 = −6 |
| z = p + b | 1 for p, 1 for b | ∂loss/∂p = −6, ∂loss/∂b = −6 |
| p = w × x | x = 3 for w | ∂loss/∂w = −6 × 3 = −18 |

After the call, `w.grad` is −18 and `b.grad` is −6, as in the table, and `x.grad` is `None`. Both gradients are negative, so raising w or b a little lowers the loss. The loss responds three times as strongly to w as to b, because w is multiplied by x, which is 3.

The intermediate results p, z, and d aren't leaves. Their derivatives pass through during the backward pass and aren't stored, so their `.grad` stays `None`. Calling `p.retain_grad()` before `backward()` keeps p's.

When a value feeds more than one operation, the derivatives arriving from each use are added. For w × w at w = 2, `w.grad` is 4, 2 from each use.

Real models compute with tensors of many numbers, not single numbers. Each node then does the same for all of them at once, as a {{< term vector-jacobian-product >}}.

## Reverse mode

Autograd is reverse-mode automatic differentiation: it applies the chain rule from the one output back to all the inputs. So one backward pass gives every weight's gradient. Counted in operations, that pass typically costs 2 to 3 times the forward pass, and always under 6 times, however many weights there are.

Forward mode, the other way to apply the chain rule, runs alongside the forward pass. It needs one pass per input, as nudging weights does. A model has many weights and one loss, so reverse mode fits training. {{< term backpropagation "Backpropagation" >}}, the method that computes a {{< term neural-network >}}'s gradients, is a special case of reverse mode.

## Freeing the graph

After the backward pass, the graph frees its saved values. Calling `loss.backward()` a second time raises an error that begins "Trying to backward through the graph a second time". Passing `retain_graph=True` to the first call keeps the saved values, so the graph can be walked again.

## Gradients add up

`backward()` adds each gradient to `.grad` instead of replacing it. Computing the same loss again and calling `backward()` a second time leaves `w.grad` at −36 and `b.grad` at −12, twice the true values. So a training loop clears the gradients before each backward pass, with `optimizer.zero_grad()`. By default it sets them to `None`.

## Updating the weights

Autograd doesn't need to track the update itself, so the update runs inside `torch.no_grad()`, where nothing is recorded:

```python
with torch.no_grad():
    w -= 0.01 * w.grad
    b -= 0.01 * b.grad
```

With a learning rate of 0.01, w becomes 2.18 and b becomes 1.06. The model now predicts 7.6, and the loss falls from 9 to 5.76. Outside `no_grad()`, changing w in place, as in `w -= 0.01`, raises an error: "a leaf Variable that requires grad is being used in an in-place operation."

## The training loop

An optimizer, such as `torch.optim.SGD`, makes that update for a list of weights. A training loop repeats four steps:

1. Clear the gradients.
2. Run the forward pass, which records a new graph.
3. Call `backward()`.
4. Let the optimizer update the weights.

```python
w = torch.tensor(2.0, requires_grad=True)
b = torch.tensor(1.0, requires_grad=True)
opt = torch.optim.SGD([w, b], lr=0.01)

for step in range(100):
    opt.zero_grad()
    loss = (w * x + b - y) ** 2
    loss.backward()
    opt.step()
```

Starting from w = 2 and b = 1, the loss and the weights after each step are:

| Step | Loss before the step | w after | b after |
|---:|---:|---:|---:|
| 1 | 9 | 2.18 | 1.06 |
| 2 | 5.76 | 2.324 | 1.108 |
| 3 | 3.6864 | 2.4392 | 1.1464 |
| 10 | 0.1621 | 2.8034 | 1.2678 |
| 20 | 0.0019 | 2.8896 | 1.2965 |
| 50 | 0.0000 | 2.9000 | 1.3000 |

In this run, the loss falls by the same factor, 0.64, at every step. By step 50, w is 2.9 and b is 1.3, which predict 10. With one data point, any w and b with 3w + b = 10 fit; these are the pair this run reached. The [Digit classifier]({{< ref "/ai/deep-learning/digit-classifier" >}}) note runs the same loop on thousands of handwritten digits.

References: [Autograd mechanics](https://docs.pytorch.org/docs/stable/notes/autograd.html), [A Gentle Introduction to torch.autograd](https://docs.pytorch.org/tutorials/beginner/blitz/autograd_tutorial.html), [torch.Tensor.backward](https://docs.pytorch.org/docs/stable/generated/torch.Tensor.backward.html), [torch.Tensor.retain_grad](https://docs.pytorch.org/docs/stable/generated/torch.Tensor.retain_grad.html), [torch.optim.Optimizer.zero_grad](https://docs.pytorch.org/docs/stable/generated/torch.optim.Optimizer.zero_grad.html), [torch.no_grad](https://docs.pytorch.org/docs/stable/generated/torch.no_grad.html), [Learning PyTorch with Examples](https://docs.pytorch.org/tutorials/beginner/pytorch_with_examples.html), [Automatic differentiation in machine learning: a survey](https://arxiv.org/abs/1502.05767) (Baydin et al., JMLR 2018), [Learning representations by back-propagating errors](https://www.nature.com/articles/323533a0) (Rumelhart, Hinton, and Williams, 1986)
