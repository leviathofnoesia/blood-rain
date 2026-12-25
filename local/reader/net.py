"""The network of the reader: for each two dots of width, how likely each sign is, and how it is packed for Blood.
`src/reading/net.blood` works out the same thing without PyTorch, so change both together."""
import base64

import numpy as np
import torch
from torch import nn


def look(a, b, step):
    return nn.Sequential(nn.Conv2d(a, b, 3, step, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU())


class Body(nn.Module):
    """`deep` is how many values each dot has at first and after each of the three looks, `rows` how many rows are left after them."""

    def __init__(self, deep, rows, wide, steps):
        super().__init__()
        self.a, self.b, self.c = look(deep[0], deep[1], (2, 1)), look(deep[1], deep[2], (2, 2)), look(deep[2], deep[3], (2, 1))
        self.d = nn.Sequential(nn.Conv1d(deep[3] * rows, wide, 3, 1, 1, bias=False), nn.BatchNorm1d(wide), nn.ReLU())
        self.e = nn.ModuleList(nn.Sequential(
            nn.Conv1d(wide, wide, 7, 1, 3, groups=wide, bias=False), nn.BatchNorm1d(wide), nn.ReLU(),
            nn.Conv1d(wide, wide, 1, bias=False), nn.BatchNorm1d(wide)) for _ in range(steps))
        self.drop = nn.Dropout(0.1)

    def forward(self, x):
        x = self.d(self.c(self.b(self.a(x))).flatten(1, 2))
        for step in self.e:
            x = torch.relu(x + step(x))
        return self.drop(x)


def packed(n):
    """All weights in the order of the layers, as base64. For each sum: what is added, the scale, and one small number for each weight."""
    out = bytearray()

    def add(w, b):
        for row, plus in zip(w.reshape(w.shape[0], -1).numpy(), b.numpy()):
            scale = max(abs(row).max() / 127, 1e-12)
            out.extend(np.array([plus, scale], "<f4").tobytes() + np.round(row / scale).astype("i1").tobytes())

    def joined(sums, norm):
        """A layer together with the normalisation behind it."""
        g = n[norm + ".weight"] / torch.sqrt(n[norm + ".running_var"] + 1e-5)
        w = n[sums + ".weight"]
        return w * g.view(-1, *[1] * (w.dim() - 1)), n[norm + ".bias"] - n[norm + ".running_mean"] * g

    for k in "abc":
        w, b = joined(k + ".0", k + ".1"); add(w.permute(0, 2, 3, 1).contiguous(), b)
    w, b = joined("d.0", "d.1"); add(w.permute(0, 2, 1).contiguous(), b)
    i = 0
    while f"e.{i}.0.weight" in n:
        add(*joined(f"e.{i}.0", f"e.{i}.1")); add(*joined(f"e.{i}.3", f"e.{i}.4")); i += 1
    add(n["out.weight"], n["out.bias"])
    return base64.b64encode(bytes(out)).decode()


class Net(Body):
    def __init__(self, signs, wide=128, steps=4):
        super().__init__([1, 16, 32, 48], 3, wide, steps)
        self.out = nn.Conv1d(wide, signs, 1)

    def forward(self, x):
        return self.out(super().forward(x))
