+++
title = 'Digit classifier'
date = '2026-12-08T17:42:46Z'
weight = 4
+++

A digit classifier reads an image of a handwritten digit and says which digit it is. This note builds one end to end: a small {{< term neural-network "neural network" >}}, trained in under a second on a laptop's CPU, that reads 95.8% of the digits written by people it never saw. Training means showing the network examples, scoring its answers with a {{< term loss >}}, and nudging every weight to lower that loss, one small {{< term batch >}} of examples at a time.

Each update is the forward pass, backward pass, and step from [Autograd]({{< ref "/ai/deep-learning/autograd" >}}), which trains a model on a single data point. With thousands of real examples, a new question comes up: has the network learned something that works on new data, or only on the examples it trained on?

The key ideas:

- The data is split into three sets with different jobs. The {{< term training-set "training set" >}} changes the weights. The {{< term validation-set "validation set" >}} chooses the settings and which weights to keep. The {{< term test-set "test set" >}}, written by other people, measures the kept weights once, at the end.
- The network reads an image's 64 pixels and gives 10 scores, one per digit. Its answer is the digit with the highest score.
- {{< term softmax >}} turns the scores into probabilities, and the loss, {{< term cross-entropy >}}, is small when the right digit gets a high probability.
- Training runs in {{< term epoch "epochs" >}}. Each epoch goes through the whole training set in shuffled batches of 32, and each batch gives one update.
- Simple checks, such as the loss before any training, catch a broken setup early.

![The process. The training set, 2,868 digits by 30 writers, feeds 50 epochs; in each, every batch of 32 goes through forward, loss, backward, and step. After each epoch, the weights are kept if their accuracy on the validation set, 955 digits by the same 30 writers, is the best so far. At the end, the kept weights are tested once on the test set, 1,797 digits by 13 other writers.](process.svg)

## The project

The program is one Python file, `digits.py`, in a project folder of its own. uv, a Python package manager, creates the project and installs PyTorch and NumPy into it:

{{< parts >}}
uv init | Create a new Python project.
--bare | Create only `pyproject.toml`, the file that describes the project, without the sample files uv adds otherwise.
digits | The project's folder, created if it doesn't exist.
{{< /parts >}}

Then, from inside the new `digits` folder:

{{< parts >}}
uv add | Add packages to the project: install them into its own environment, `.venv`, list them in `pyproject.toml`, and record their exact versions in `uv.lock`.
torch numpy | PyTorch, and NumPy, which reads the dataset's text files.
{{< /parts >}}

The code on this page, in order, makes up `digits.py`, saved in the same folder. It downloads the dataset on its first run, prints one line per epoch, and ends with the test accuracy:

{{< parts >}}
uv run | Run a command in the project's environment.
python digits.py | Run the program.
{{< /parts >}}

After a run, the folder holds:

```text
digits/
├── .venv/           the environment uv created
├── pyproject.toml   the project and its dependencies
├── uv.lock          the exact versions installed
├── digits.py        the program on this page
├── optdigits.zip    the dataset, downloaded on the first run
└── digits.pth       the trained weights, saved by the program
```

The numbers on this page come from Python 3.12, PyTorch 2.15.0, and NumPy 2.5.5.

## The data

The digits come from forms that 43 people filled in by hand. E. Alpaydin and C. Kaynak used programs from NIST, the US standards institute, to cut each digit out of the scanned forms as a 32 × 32 grid of black and white pixels, and published the result in 1998. They then cut each grid into 4 × 4 blocks and counted the black pixels in each block. That turns each digit into an 8 × 8 image whose 64 pixels are counts from 0 to 16. The smaller image has 16 times fewer numbers, and, as the authors note, small distortions in the writing change it less.

![On the left, a handwritten 3 as an 8 × 8 grid, each square showing its count, from 0 for blank to 16 for fully dark. On the right, one small image of each digit from 0 to 9.](digits.svg)

The dataset comes as two files. `optdigits.tra` holds 3,823 digits written by 30 people, and `optdigits.tes` holds 1,797 digits written by 13 other people. Each line is one digit: its 64 counts, then its label, the digit it shows. Each digit appears about equally often, about 380 times in the first file and 180 in the second, so guessing at random is right 10% of the time.

```python
import os
import urllib.request
import zipfile

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset

# Download the dataset once: a zip holding the two files.
URL = ("https://archive.ics.uci.edu/static/public/80/"
       "optical+recognition+of+handwritten+digits.zip")
if not os.path.exists("optdigits.zip"):
    urllib.request.urlretrieve(URL, "optdigits.zip")
archive = zipfile.ZipFile("optdigits.zip")

MAX_COUNT = 16  # a 4 x 4 block has at most 16 black pixels


def load(name):
    # Each line: the pixel counts, then the label, 0 to 9.
    rows = np.loadtxt(archive.open(name), delimiter=",",
                      dtype=np.int64)
    counts = torch.tensor(rows[:, :-1], dtype=torch.float32)
    labels = torch.tensor(rows[:, -1])
    return counts / MAX_COUNT, labels  # pixels from 0 to 1


# 3,823 digits by 30 writers, for training and validation.
X, y = load("optdigits.tra")
# 1,797 digits by 13 other writers, for the test.
X_test, y_test = load("optdigits.tes")
```

To the network, an image is its 64 counts in a row, a vector \(x\). `X` holds all the images of a file as a tensor, PyTorch's array of numbers, with one row of 64 per digit, and `y` holds their labels.

The program divides the counts by `MAX_COUNT`, 16, so each lies between 0 and 1. That matters: a first-layer weight's update is proportional to the pixel it multiplies, as the gradients section shows, so raw counts make those updates up to 16 times as large. Without the division, the same program never gets past guessing; its validation accuracy peaks at 11.0%.

## Training, validation, and test sets

The goal is a classifier that reads digits from anyone, not only from the 30 people whose digits it trains on. So the test set is the digits from the 13 other people, and it is used once, at the end. The dataset's authors set it up that way and called it "the actual quality measure".

Training also needs choices along the way, such as the learning rate or which epoch's weights to keep. Choices made by looking at the test set would tune the network to those particular digits, and the test would stop measuring new data. So the program holds a quarter of the first file back as a validation set, as the dataset's authors did, and makes the choices with it. The rest is the training set, the only data the weights learn from. Because the validation digits come from the same 30 writers as the training digits, validation accuracy tends to read higher than test accuracy.

```python
# Fix the random numbers PyTorch draws: the split below, the
# starting weights, and the order of the batches. Then every
# run gives the same results. Any fixed number works.
torch.manual_seed(0)

VAL_FRACTION = 0.25  # share of the first file held back
n_val = int(len(X) * VAL_FRACTION)
order = torch.randperm(len(X))  # the row numbers, shuffled
X_val, y_val = X[order[:n_val]], y[order[:n_val]]
X_train, y_train = X[order[n_val:]], y[order[n_val:]]

BATCH_SIZE = 32
# Batches of training digits, in a new order each epoch.
train_loader = DataLoader(TensorDataset(X_train, y_train),
                          batch_size=BATCH_SIZE, shuffle=True)
```

The split comes from `VAL_FRACTION` rather than a fixed count: `int(3823 × 0.25)` is 955 validation digits, which leaves 2,868 for training. `randperm(len(X))` returns the row numbers 0 to 3,822 in random order, so each set is a random sample of the first file. The `DataLoader` hands the training set out in batches of `BATCH_SIZE`, in a new random order each epoch.

`torch.manual_seed(0)` makes those random draws, and the starting weights, the same on every run. Without it, every run would print slightly different numbers, and a change to the program couldn't be told apart from chance. The value 0 doesn't matter; the sections below run several seeds to show how much results vary.

## The network

The network turns an image's 64 pixels, a vector \(x\), into 10 scores \(z\), one per digit, in three steps:

$$
a = W_1 x + b_1, \qquad h = \max(0, a), \qquad z = W_2 h + b_2
$$

\(W_1\) is a 32 × 64 matrix of weights and \(b_1\) a vector of 32 biases, so each of the 32 hidden units in \(a\) is a weighted sum of all 64 pixels plus a bias. {{< term relu "ReLU" >}}, \(\max(0, a)\), sets the negative ones to 0; without it, the two layers would multiply out to a single one. The second layer, a 10 × 32 matrix \(W_2\) and 10 biases \(b_2\), turns the hidden units into the scores, which deep learning calls {{< term logit "logits" >}}. The network's answer is the digit with the highest score.

```python
PIXELS = X.shape[1]  # 64 inputs, one per pixel
DIGITS = 10          # 10 outputs, one score per digit
HIDDEN = 32          # hidden units between them

model = torch.nn.Sequential(
    torch.nn.Linear(PIXELS, HIDDEN),  # a = W1 x + b1
    torch.nn.ReLU(),                  # h = max(0, a)
    torch.nn.Linear(HIDDEN, DIGITS),  # z = W2 h + b2
)

LEARNING_RATE = 0.5
# Each step, for every weight w: w = w - LEARNING_RATE * dL/dw
optimizer = torch.optim.SGD(model.parameters(),
                            lr=LEARNING_RATE)
```

`PIXELS` and `DIGITS` come from the data. `HIDDEN` is a choice, made with the validation set below. The network has 2,410 weights and biases, which start as small random numbers. The optimizer, `torch.optim.SGD`, changes them after each batch, by the rule the gradients section gives, and the {{< term learning-rate "learning rate" >}} sets the size of each step.

## The loss

The loss compares the 10 scores with the label in two steps. {{< term softmax "Softmax" >}} turns the scores into probabilities:

$$
p_i = \frac{e^{z_i}}{e^{z_0} + e^{z_1} + \cdots + e^{z_9}}
$$

Raising e, about 2.718, to the power of each score makes it positive and keeps the highest score highest, and dividing by the sum makes the ten add up to 1. A score 1 higher than another gets about 2.7 times its probability, so a clear lead in score becomes a strong lead in probability. {{< term cross-entropy "Cross-entropy" >}} then scores the probability of the right digit \(k\):

$$
L = -\ln p_k
$$

| \(p_k\), the probability of the right digit | 0.01 | 0.1 | 0.5 | 0.9 | 1 |
|---|---:|---:|---:|---:|---:|
| \(L = -\ln p_k\) | 4.61 | 2.30 | 0.69 | 0.11 | 0 |

A confident wrong answer costs a lot, and a confident right one almost nothing. For a batch, the loss is the average over its images. The log comes from asking for every training label at once: the probability of getting every training label right is the product of the right digits' probabilities, and the log turns that product into a sum, so lowering the average loss raises that product. `F.cross_entropy` does softmax, the log, and the average from the scores and the labels.

The first training image is a 3. The untrained network gives it scores between −0.226 and 0.125, so softmax gives every digit between 0.082 and 0.117: the network is guessing. The 3 gets 0.102, so the loss is \(-\ln 0.102 = 2.28\).

## The gradients

Training needs the derivative of the loss with respect to every weight. The backward pass starts at the scores, where softmax and cross-entropy together give a simple result:

$$
\frac{\partial L}{\partial z_i} = p_i - t_i
$$

Here \(t\) is the label as a vector: 1 for the right digit and 0 for the others. For the 3, the derivative is \(0.102 - 1 = -0.898\) at digit 3 and 0.117 at digit 0, its probability. A step against it raises the right digit's score and lowers each other score in proportion to the probability it took. The result follows from writing the loss as \(L = -z_k + \ln(e^{z_0} + \cdots + e^{z_9})\): the second part's derivative is \(p_i\), and the first adds −1 for the right digit.

The {{< term chain-rule "chain rule" >}} carries this back through the layers, and every weight follows one pattern: its derivative is the error at the unit it feeds times the input it multiplies. For the second-layer weight from hidden unit \(j\) to the score for digit \(i\):

$$
\frac{\partial L}{\partial (W_2)_{ij}} = (p_i - t_i)\, h_j
$$

A bias is like a weight whose input is always 1, so its derivative is the error alone, \(p_i - t_i\). The first layer has the same form, with the pixel \(x_j\) as the input. A hidden unit's error collects the errors of the 10 scores it feeds, each times the weight between them, and is 0 when ReLU set the unit to 0, because then a small change to its input doesn't change its output. For the first training image, 21 of the 32 hidden units are 0, so their rows of \(W_1\) don't change. The first layer's derivatives are proportional to the pixels, which is why the program scales them to 0 to 1. {{< term autograd "Autograd" >}} computes all of these derivatives.

SGD, stochastic {{< term gradient-descent "gradient descent" >}}, then moves every weight against its derivative, averaged over the batch and scaled by the learning rate \(\eta\):

$$
w \leftarrow w - \eta\, \frac{\partial L}{\partial w}
$$

Stochastic means random: each step uses the derivative from a random batch rather than from the whole training set. It is a noisy estimate of the whole set's, but averaged over all the batches that could be drawn, it equals it.

To see one update by hand, take \((b_2)_3\), the bias added to the score for 3. Its derivative is \(p_3 - t_3\), averaged over the batch. The first batch of 32 holds six 3s, so \(t_3\) averages \(6/32 = 0.1875\), and the untrained network gives 3 an average probability of 0.0981. The derivative is \(0.0981 - 0.1875 = -0.0894\): negative, because the network gives 3 less probability than its share of the batch. The bias starts at −0.0746 and moves the other way: \(-0.0746 - 0.5 \times (-0.0894) = -0.0299\). PyTorch's `backward()` and `step()` give the same numbers. All 2,410 weights and biases move at once, each by its own derivative, and the loss on that batch falls from 2.286 to 2.229.

## The loop

The loop repeats that update for every batch, and the whole pass over the training set for `EPOCHS` epochs. After each epoch it measures accuracy, the share of digits the network reads correctly, on the training and validation sets, and saves the weights whenever validation accuracy is the best so far:

```python
def accuracy(X, y):
    """The share of images whose highest score is the label."""
    model.eval()                # evaluation mode
    with torch.no_grad():       # no graph: no backward pass
        predictions = model(X).argmax(dim=1)  # best digit
    return (predictions == y).float().mean().item()


EPOCHS = 50
best = 0.0                      # best validation accuracy
for epoch in range(1, EPOCHS + 1):
    model.train()               # training mode
    total = 0.0                 # sum of losses this epoch
    for xb, yb in train_loader:
        loss = F.cross_entropy(model(xb), yb)  # forward
        optimizer.zero_grad()   # clear old gradients
        loss.backward()         # backward: all derivatives
        optimizer.step()        # update every weight
        total += loss.item() * len(xb)
    train_acc = accuracy(X_train, y_train)
    val_acc = accuracy(X_val, y_val)
    if val_acc > best:          # save the best weights so far
        best = val_acc
        torch.save(model.state_dict(), "digits.pth")
    print(f"epoch {epoch:2d}  "
          f"loss {total / len(X_train):.3f}  "
          f"train {train_acc:.3f}  "
          f"val {val_acc:.3f}")
```

Each epoch, the `DataLoader` hands out 90 batches, 89 of 32 digits and a last one of 20, so 50 epochs make 4,500 updates. `optimizer.zero_grad()` comes before each backward pass because `backward()` adds each new derivative to the one already stored rather than replacing it, as the Autograd note shows. Without it, each step would use the gradients of every batch so far.

`accuracy` only runs the network. `torch.no_grad()` skips recording the {{< term computation-graph "computation graph" >}}, which only a backward pass needs. `model.eval()` and `model.train()` switch the network between evaluation mode and training mode. Some kinds of layer act differently in the two; this network has none, so here the calls change nothing, but they keep the code correct if one is added.

On an Apple M5 Pro's CPU, the 50 epochs take 0.73 seconds. Some of the epochs the program prints:

| Epoch | Loss | Training accuracy | Validation accuracy |
|---:|---:|---:|---:|
| 1 | 0.942 | 92.0% | 91.9% |
| 2 | 0.214 | 94.2% | 91.6% |
| 5 | 0.109 | 96.4% | 94.5% |
| 10 | 0.061 | 98.2% | 95.6% |
| 20 | 0.028 | 98.2% | 95.4% |
| 30 | 0.012 | 99.97% | 97.5% |
| 50 | 0.004 | 100.0% | 97.4% |

The loss is averaged over the epoch's batches, while the weights were still changing; the accuracies are measured after the epoch. Most of the learning happens in the first few epochs. Training accuracy keeps rising until, from epoch 47 on, the network reads every training digit correctly. Validation accuracy stops rising well before that: from epoch 25 on, it stays between 96.2% and 97.5%.

The gap between the two is the network doing better on digits it trained on than on others. If validation accuracy started to fall while training accuracy still rose, the network would be {{< term overfitting >}}: fitting the training digits' quirks rather than what digits share. Here it levels off but doesn't fall.

![Accuracy after each epoch, from 1 to 50. Training accuracy, solid, rises from 92% to 100%, with dips in the early epochs. Validation accuracy, dashed, rises from 92% to between 96% and 97.5%, and stays below it. In blue, one point: the test accuracy of the weights from epoch 30, 95.8%.](accuracy.svg)

Validation accuracy was highest, 97.5%, after epoch 30, so `digits.pth` holds the weights from that epoch. Keeping the weights from the best validation epoch, rather than the last, is the idea behind early stopping, which also ends training once validation accuracy stops improving. It guards against overfitting when training runs on past the best point.

## Choosing the settings

The program has four settings that aren't fixed by the data: the learning rate, the number of hidden units, the batch size, and the number of epochs. Each was chosen the same way: run the program with several values, each with seeds 0 to 4, and compare the best validation accuracy, averaged over the five runs. One seed alone isn't enough, because results vary by about a point from seed to seed. Each setting was varied with the others at their final values, and the test set played no part.

The learning rate matters most:

| Learning rate | 0.01 | 0.05 | 0.1 | 0.2 | 0.5 | 1.0 | 2.0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Validation accuracy | 94.6% | 96.6% | 97.1% | 97.5% | 98.0% | 97.8% | 19.5% |

Too small, and 50 epochs of small steps don't get far. Too large, and a step can go past the low point the gradient pointed toward, so validation accuracy jumps around: in the seed-0 run, it drops by more than 3 points from one epoch to the next once at 0.5 and five times at 1.0. At 2.0, the network barely learns. 0.5 is the best of these.

More hidden units give the network more weights to fit with:

| Hidden units | 8 | 16 | 32 | 64 | 128 |
|---|---:|---:|---:|---:|---:|
| Weights and biases | 610 | 1,210 | 2,410 | 4,810 | 9,610 |
| Validation accuracy | 96.7% | 97.6% | 98.0% | 97.9% | 98.0% |

Accuracy rises up to 32 units and then stays level, within the variation between seeds, so 32 is enough.

The batch size trades updates against speed. Bengio's practical recommendations for training call 32 "a good default value": a batch of more than about 10 lets the computer use matrix-matrix products, which are faster than one image at a time, but a larger batch makes fewer updates per epoch.

| Batch size | Updates per epoch | Validation accuracy | Seconds for 50 epochs |
|---:|---:|---:|---:|
| 8 | 359 | 98.0% | 2.39 |
| 32 | 90 | 98.0% | 0.71 |
| 128 | 23 | 97.3% | 0.28 |
| 512 | 6 | 96.4% | 0.18 |

Here a batch of 8 makes four times as many updates and reaches the same accuracy as 32, but takes three times as long. Larger batches are faster but, in 50 epochs, less accurate.

The number of epochs only needs to be large enough. Across seeds 0 to 5, the best validation epoch falls between 24 and 44, so 50 leaves room, and the program keeps the best epoch's weights anyway.

## Checking the setup

A training run can print falling losses and still be wrong. Andrej Karpathy's [recipe for training neural networks](https://karpathy.github.io/2019/04/25/recipe/) suggests checks that each give a number to compare with what it should be. Three of them, each a small change to the program:

- The loss before any training. With small random starting weights, the scores start close together, so an untrained network should spread its probability about evenly over the 10 digits, about 0.1 each, and its loss should be about \(-\ln 0.1 = 2.303\). On the training set, it is 2.292. A much larger number would mean the network starts out confidently wrong.
- A network trained on blank images. The same program, with every image replaced by zeros, reaches 9.1% on validation and 9.9% on the test set, the same as guessing. So the real network's accuracy comes from the pixels.
- Fitting two images. Trained on just one 3 and one 8, the network should fit them perfectly. Its loss falls from 2.180 to 0.066 in 50 steps and to 0.0019 in 1,000. A network or loop that can't do this usually has a bug.

## Results on new writers

```python
# Test once, with the weights that did best on validation.
state = torch.load("digits.pth", weights_only=True)
model.load_state_dict(state)
print(f"test accuracy {accuracy(X_test, y_test):.3f}")
```

On the 1,797 test digits, the network reads 1,722 correctly: 95.8%. That is lower than the 97.5% on validation, for two reasons. The kept weights and the settings were picked for doing well on validation, and the test writers are new. How much the new writers matter can be measured: pool both files and split them at random into sets of the same sizes, so the test writers also wrote training digits. Five runs each, with seeds 1 to 5:

| How the test digits are chosen | Test accuracy |
|---|---|
| The 13 other writers | 95.4% to 96.0% |
| At random from all 43 writers, each also in training | 96.3% to 97.9% |

The 75 mistakes aren't spread evenly. The most common is a 7 read as a 5, 11 times. Next are 2 read as 1, 8 read as 1, and 3 read as 2, 6 times each. By digit, the network is worst at 7s, getting 89.4% of them right, then 8s, at 90.8%, and 3s, at 91.8%, and best at 0s, at 99.4%. In most of the 7s read as 5, the top bar bends down at its left end, which looks like the top of a 5.

![Twelve test digits the network misread, with the probability it gave its answer. Four 7s, each with a top bar that bends down at the left, read as 5 with probabilities from 80% to over 99%. Also a 2 read as 1, an 8 read as 1, a 3 read as 2, a 3 read as 5, a 7 read as 9, a 1 read as 8, a 6 read as 4, and an 8 read as 9.](mistakes.svg)

To judge 95.8%, compare it with simpler methods:

| Method | Test accuracy |
|---|---:|
| Guessing | 10% |
| This network, trained on blank images | 9.9% |
| This network | 95.8% |
| Nearest neighbor: the label of the most similar image in the first file | 98.0% |

Nearest neighbor compares each test image with all 3,823 images in the first file and copies the label of the closest one. Closest means the smallest distance: the square root of the sum of the squared differences between the 64 pixels. The dataset's authors report the same 98.0%. On this data it beats the network. It keeps all 244,672 pixel values and compares each new image with every one of them, while the network keeps 2,410 numbers and answers with two small matrix products. So 95.8% is far better than guessing, but a simpler method does better on this data.

## Saving and loading

A model's `state_dict` holds its learned numbers, a dictionary of four tensors: `0.weight` (32 × 64), `0.bias` (32), `2.weight` (10 × 32), and `2.bias` (10). The names come from each layer's position in the `Sequential`; the ReLU, at position 1, has no numbers to learn. `torch.save` writes them to `digits.pth`, 11,859 bytes. The 2,410 numbers take 9,640 bytes as 32-bit floats; the rest describes them.

The file holds numbers only, not the code that uses them. To use it, a program first builds a network with the same layers, then copies the numbers in with `load_state_dict`; a network loaded that way gives exactly the same outputs as the trained one. `weights_only=True`, the default since PyTorch 2.6, loads only tensors and plain data, because the file's description is a pickle, Python's format for saving objects, and an unrestricted pickle can run code.

References: [Optical Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits) (Alpaydin and Kaynak, UCI Machine Learning Repository, 1998, CC BY 4.0), [A Recipe for Training Neural Networks](https://karpathy.github.io/2019/04/25/recipe/) (Karpathy, 2019), [Deep Learning, chapter 5.3: Hyperparameters and Validation Sets](https://www.deeplearningbook.org/contents/ml.html), [chapter 6.2.2.3: Softmax Units](https://www.deeplearningbook.org/contents/mlp.html), and [chapter 7.8: Early Stopping](https://www.deeplearningbook.org/contents/regularization.html) (Goodfellow, Bengio, and Courville, 2016), [Practical Recommendations for Gradient-Based Training of Deep Architectures](https://arxiv.org/abs/1206.5533) (Bengio, 2012), [torch.nn.Linear](https://docs.pytorch.org/docs/stable/generated/torch.nn.Linear.html), [torch.optim.SGD](https://docs.pytorch.org/docs/stable/generated/torch.optim.SGD.html), [torch.nn.CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html), [torch.utils.data](https://docs.pytorch.org/docs/stable/data.html), [Reproducibility](https://docs.pytorch.org/docs/stable/notes/randomness.html), [torch.nn.Module.eval](https://docs.pytorch.org/docs/stable/generated/torch.nn.Module.html#torch.nn.Module.eval), [Saving and Loading Models](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html), [Serialization semantics](https://docs.pytorch.org/docs/stable/notes/serialization.html)
