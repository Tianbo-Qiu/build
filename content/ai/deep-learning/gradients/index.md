+++
title = 'Gradients'
date = '2026-12-06T18:53:47Z'
weight = 1
+++

A model is a function with adjustable numbers inside it, called weights, and its {{< term loss >}} is one number that says how wrong its outputs are. Training wants a smaller loss, so it needs to know, for each weight, which way to turn it and how much that would help. A gradient answers exactly that: for every input of a function, how fast the result changes when that input moves. Picture the loss as the height of a hillside and the weights as your position on it; the gradient is the arrow pointing the steepest way up, so training steps the other way. The picture is exact for two weights; with millions of weights there are millions of directions to step in, but the arrow means the same thing.

The ideas, from one number to many:

- {{< term partial-derivative "Partial derivative" >}}: how the result changes when one input moves and every other input stays where it is, written ∂f/∂w₁.
- Gradient: all the partial derivatives of one number, arranged in the shape of the inputs, written ∇f. It points the way the number rises fastest. For a 2 × 3 weight matrix, the gradient is another 2 × 3 matrix.
- {{< term jacobian >}}: when the result is several numbers, the gradients of each of them, stacked as the rows of a table.
- In PyTorch: after `loss.backward()`, each weight's `.grad` holds its gradient, the same shape as the weight.

## Partial derivatives

The simplest way to see how a function responds to an input is to nudge the input and watch. Take f(w₁, w₂) = w₁² + 3w₂ at w₁ = 1 and w₂ = 2, where f is 7. Nudge w₁ from 1 to 1.001 and leave w₂ alone: w₁² becomes 1.002001, so f rises by about 0.002, twice the nudge. Nudge w₂ by 0.001 instead and f rises by 0.003, three times the nudge.

Those ratios, for a nudge small enough, are the partial derivatives: ∂f/∂w₁ = 2 and ∂f/∂w₂ = 3. "Partial" means each one moves a single input and holds the rest still. Calculus gives the same numbers without nudging: w₁² changes at the rate 2w₁, which is 2 at w₁ = 1, and 3w₂ changes at the rate 3. PyTorch's {{< term autograd >}} gives the same pair, [2, 3].

## The gradient points uphill

Stand on the hillside at (1, 2). The slope under your feet is 2 facing along w₁, and 3 facing along w₂. The gradient puts the two slopes together as one arrow, ∇f = (2, 3). A step in any other direction mixes them: a direction (a, b), one unit long, changes f at the rate 2a + 3b. Measured at the same point:

| Direction | Rate at which f changes |
|---|---|
| w₁ only | 2 |
| w₂ only | 3 |
| along the gradient | 3.606, the fastest rise |
| against the gradient | −3.606, the fastest fall |
| across the gradient | 0, level ground |

No direction climbs faster than the gradient's own, and its rate, 3.606, is the arrow's length, √(2² + 3²). So the gradient points straight uphill, and its negative straight downhill. {{< term gradient-descent "Gradient descent" >}} takes a small step against it, w − η∇f, where the learning rate η sets the step's size.

## Gradients of tensors

A real model has thousands or billions of weights, kept in tensors, arrays of numbers such as a matrix. The idea doesn't change: one partial derivative per number. Take y = W x, with W a 2 × 3 matrix and x = (1, 2, 3). Each y is a row of W times x, entry by entry, added up: y₁ = 0.1 × 1 + 0.2 × 2 + 0.3 × 3 = 1.4, and y₂ = 0.4 × 1 + 0.5 × 2 + 0.6 × 3 = 3.2. The loss is L = y₁² + y₂² = 12.2.

W has six numbers, so L has six partial derivatives, and PyTorch stores them in `W.grad` in W's own shape. Each follows from the {{< term chain-rule >}}. Take W's entry in row 1, column 3, which is 0.3: it touches only y₁, which it multiplies by x₃ = 3, so y₁ moves 3 per unit of that entry, and L moves 2y₁ = 2.8 per unit of y₁. So L moves 2.8 × 3 = 8.4 per unit of that entry, and every entry works the same way: 2 times its row's y, times its column's x.

![A weight matrix and its gradient. Forward: W, a 2 × 3 matrix with rows 0.1, 0.2, 0.3 and 0.4, 0.5, 0.6, times x = (1, 2, 3) gives y = (1.4, 3.2), and the loss L = y₁² + y₂² is 12.2. Below, in blue: W.grad is also 2 × 3, with rows 2.8, 5.6, 8.4 and 6.4, 12.8, 19.2, because each entry is 2 times its row's y, times its column's x.](shapes.svg)

Because the gradient has the weight's shape, an optimizer updates every entry at once: W − η × W.grad subtracts entry by entry.

## Many outputs: the Jacobian

Inside a network, most steps output many numbers, like y here, and the loss comes only at the end. To pass the loss's slopes back through such a step, each output's own slopes are needed. The output y has two numbers, so it has no single gradient: y₁ has its own gradient with respect to x, three numbers, and so does y₂. Stacked as rows, they form the 2 × 3 Jacobian. For y = W x it is W itself, because y₁ changes 0.1, 0.2, and 0.3 per unit of x₁, x₂, and x₃.

PyTorch's `backward()` starts from one number, so called on y it raises "grad can be implicitly created only for scalar outputs". Given a vector v, `y.backward(v)` computes v times the Jacobian, a {{< term vector-jacobian-product >}}: v₁ times row 1 plus v₂ times row 2. With v = (1, 0), that is row 1, y₁'s gradient, (0.1, 0.2, 0.3). With v = (2.8, 6.4), how much L moves per unit of y₁ and of y₂, it is 2.8 × (0.1, 0.2, 0.3) + 6.4 × (0.4, 0.5, 0.6) = (2.84, 3.76, 4.68): the gradient of L with respect to x, the same that `L.backward()` gives. That is how {{< term backpropagation >}} carries the loss's slopes back through a step whose result is a tensor.

References: [Deep Learning, section 4.3: Gradient-Based Optimization](https://www.deeplearningbook.org/contents/numerical.html) (Goodfellow, Bengio, and Courville, 2016), [torch.Tensor.backward](https://docs.pytorch.org/docs/stable/generated/torch.Tensor.backward.html), [A Gentle Introduction to torch.autograd](https://docs.pytorch.org/tutorials/beginner/blitz/autograd_tutorial.html)
