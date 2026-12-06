+++
title = 'Backpropagation'
date = '2026-12-06T06:29:58Z'
weight = 2
+++

Backpropagation is how a neural network works out which way to change each weight so that its {{< term loss >}}, the one number that scores its output, gets smaller. It builds on [Gradients]({{< ref "/ai/deep-learning/gradients" >}}), which explains what a weight's gradient is. It works in two passes:

- Forward: the input goes through the network's steps, such as multiply, add, and squash, and comes out as a loss.
- Backward: starting from the loss, each step is visited in reverse, and every weight gets its {{< term gradient >}}: how much the loss changes when that weight changes.

Each step of the backward pass does one small thing. It receives a number from the step after it, how much the loss changes per unit of this step's result. It multiplies that number by its own local derivative, how much its result changes per unit of its input, and hands the product to the step before. That multiply-and-pass-back is the {{< term chain-rule >}}.

Without backpropagation, each weight's effect would be measured by nudging it and running the network again, one run per weight, or someone would derive a formula for the whole network by hand. Backpropagation gets every weight's gradient from one backward pass, which costs only a few times as much as the forward pass.

## The chain rule

A derivative is a rate: how far an output moves per unit its input moves. Along a chain of steps, the rates multiply. If x moves u 3 times as fast, and u moves y 14 times as fast, then x moves y 3 × 14 = 42 times as fast. In symbols, dy/dx = dy/du × du/dx.

For example, y = (3x + 1)² is two steps: u = 3x + 1, then y = u². At x = 2, u is 7. The first step's rate is 3, and the second's is 2u = 14, so dy/dx = 42. Nudging x from 2 to 2.001 raises y from 49 to 49.042, about 42 times the nudge, which confirms it.

When a value reaches the output along more than one path, the rates of the paths are added. In y = x × x, x is used twice, and each use contributes x, so dy/dx = x + x = 2x. At x = 2 that is 4.

![Two examples. Along a chain, rates multiply: x = 2 goes into u = 3x + 1 = 7, with du/dx = 3, and u goes into y = u² = 49, with dy/du = 2u = 14, so dy/dx = 3 × 14 = 42. Across paths, rates add: x = 2 is used twice in y = x × x = 4, each use contributing 2, so dy/dx = 2 + 2 = 4.](rule.svg)

## One neuron

A neuron is the smallest real piece of a network. It multiplies its input by a weight, adds a bias, and squashes the sum: u = w × x, z = u + b, and a = σ(z). The sigmoid σ(z) = 1 / (1 + e⁻ᶻ) turns any number into one between 0 and 1, read as the chance that the answer y is 1.

The loss is binary cross-entropy, L = −[y log a + (1 − y) log(1 − a)]. When y is 1 it is −log a: near 0 when a is near 1, and large when a is near 0. With x = 2, y = 1, w = 0.5, and b = −0.5, the forward pass gives u = 1, z = 0.5, a = 0.6225, and L = 0.4741.

![One neuron as a graph, with x = 2, w = 0.5, b = −0.5, and y = 1. Forward, left to right: u = w × x is 1, z = u + b is 0.5, a = σ(z) is 0.6225, and the loss L = −log a is 0.4741. The local derivatives are du/dw = x = 2, dz/du = 1, da/dz = 0.235, and dL/da = −1/a. Backward, right to left, in blue: ∂L/∂L is 1, ∂L/∂a is −1.607, ∂L/∂z and ∂L/∂u are −0.378, so b.grad is −0.378 and w.grad is −0.755. x and y get no gradient.](neuron.svg)

The backward pass starts at the loss with 1, and each step multiplies by its local derivative, right to left. The sigmoid's local derivative is σ(z)(1 − σ(z)), which is a(1 − a), so it reuses a, the value the forward pass already computed:

| Step | Local derivative | Derivative of the loss |
|---|---|---|
| L = −log a | dL/da = −1/a = −1.607 | ∂L/∂a = −1.607 |
| a = σ(z) | da/dz = a(1 − a) = 0.235 | ∂L/∂z = −1.607 × 0.235 = −0.378 |
| z = u + b | dz/du = 1, dz/db = 1 | ∂L/∂u = −0.378, ∂L/∂b = −0.378 |
| u = w × x | du/dw = x = 2 | ∂L/∂w = −0.378 × 2 = −0.755 |

PyTorch's {{< term autograd >}} gives the same −0.755 and −0.378. The value at z, −0.378, is exactly a − y, the gap between the prediction and the answer. Both gradients are negative, so raising w and b a little raises a toward 1 and lowers the loss. One step of {{< term gradient-descent >}} with a learning rate of 0.5 moves w to 0.878 and b to −0.311, and the loss falls from 0.474 to 0.212.

## How common steps pass derivatives back

Each kind of operation passes the arriving derivative back in its own way, and a few patterns cover most of a network:

| Operation | What each input gets back |
|---|---|
| add, z = u + b | the arriving derivative, unchanged |
| multiply, u = w × x | the arriving derivative times the other input: w gets it times x, and x gets it times w |
| max, such as ReLU = max(0, z) | the arriving derivative if it was the larger input, and 0 otherwise |
| sigmoid, a = σ(z) | the arriving derivative times a(1 − a), which is at most 0.25 |

The sigmoid's factor is 0.25 at z = 0, 0.105 at z = 2, and 0.0066 at z = 5, so a sigmoid whose input is far from 0 passes back almost nothing: it has saturated. Through ten sigmoids in a row, the product of their factors is at most 0.25¹⁰, about one millionth, so the weights early in the chain get tiny gradients. Widespread saturation makes gradient-based learning very difficult, which is why hidden layers now usually use ReLU. Its local derivative is 1 whenever its input is positive, so derivatives pass through it at full size.

## Why right to left

∂L/∂w and ∂L/∂b both start with the same product, ∂L/∂z, so working back from the loss computes it once and both weights reuse it. In a network with millions of weights, the product up to each value is shared by every weight upstream of it, so one backward pass gives every weight's gradient. Storing each value's derivative of the loss and filling them in order, from the loss back, is a form of dynamic programming. Without that reuse, a complicated graph can repeat the same products exponentially many times.

Going left to right instead, the way forward-mode differentiation does, takes one pass per input. That is cheaper only when a function has few inputs and many outputs, the opposite of training, where millions of weights feed one loss.

In a real network the values are tensors, arrays of many numbers. A step's local derivatives then form a {{< term jacobian >}}, a table of the derivative of each output number with respect to each input number, and the backward pass multiplies the gradient that reached a step by that table, a {{< term vector-jacobian-product >}}. [Autograd]({{< ref "/ai/deep-learning/autograd" >}}) shows PyTorch doing this one recorded operation at a time.

References: [Deep Learning, sections 6.3 and 6.5: hidden units, and back-propagation](https://www.deeplearningbook.org/contents/mlp.html) and [section 3.10, the sigmoid's derivative](https://www.deeplearningbook.org/contents/prob.html) (Goodfellow, Bengio, and Courville, 2016), [Learning representations by back-propagating errors](https://www.nature.com/articles/323533a0) (Rumelhart, Hinton, and Williams, 1986), [Automatic differentiation in machine learning: a survey](https://arxiv.org/abs/1502.05767) (Baydin et al., JMLR 2018), [CS231n: Backpropagation, Intuitions](https://cs231n.github.io/optimization-2/), [torch.nn.BCELoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.BCELoss.html)
