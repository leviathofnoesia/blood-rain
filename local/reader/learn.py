"""Trains the network of the reader on an NVIDIA card. Started by `make.py learn`. Every 40th page is kept out, to judge by."""
import collections, time

import numpy as np
import torch
import torch.nn.functional as F

from net import Net

# The card needs most of a second to get ready for each new size, so lines are filled up to one of these.
WIDTHS, MANY = (64, 128, 192, 256, 384, 512, 768, 1024, 1600), (128, 64, 32)


def wrong_signs(a, b):
    row = list(range(len(b) + 1))
    for i, c in enumerate(a):
        new = [i + 1]
        for j, d in enumerate(b): new.append(min(row[j] + (c != d), row[j + 1] + 1, new[j] + 1))
        row = new
    return row[-1]


class Lines:
    def __init__(self, folder):
        dots, starts, wide, text, page, n = [], [], [], [], [], 0
        for f in sorted(folder.glob("*.npz")):
            z = np.load(f, allow_pickle=True)
            starts.append(np.concatenate([[0], np.cumsum(z["w"])])[:-1] + n)
            dots.append(z["dots"]); wide.append(z["w"]); page.append(z["page"]); n += len(z["dots"])
            text += [t.replace("\u00a0", " ") for t in z["text"]]
        self.dots = torch.from_numpy(np.concatenate(dots)).cuda()
        self.starts, self.wide, self.page, self.text = np.concatenate(starts), np.concatenate(wide), np.concatenate(page), text

    def take(self, ids, spoil):
        most = next(w for w in WIDTHS if w >= self.wide[ids].max())
        x = torch.arange(most, device="cuda")[None]
        at = x + torch.from_numpy(self.starts[ids]).cuda()[:, None]
        dots = (self.dots[at.clamp(max=len(self.dots) - 1)].float() - 128) / 127
        dots = dots * (x < torch.from_numpy(self.wide[ids]).cuda()[:, None])[:, :, None]
        dots = dots.transpose(1, 2)[:, None]
        return self.spoiled(dots) if spoil else dots

    @staticmethod
    def spoiled(x):
        """Moves, slants, blurs, fades and sprinkles the lines a little, each in its own way."""
        n = len(x)
        r = lambda: torch.rand(n, 1, 1, 1, device="cuda")
        turn = torch.zeros(n, 2, 3, device="cuda")
        turn[:, 0, 0] = 1
        turn[:, 0, 1] = (r()[:, 0, 0, 0] - .5) * .3 * 24 / x.shape[3]
        turn[:, 1, 1] = .93 + .17 * r()[:, 0, 0, 0]
        turn[:, 1, 2] = (r()[:, 0, 0, 0] - .5) * .12
        x = F.grid_sample(x, F.affine_grid(turn, x.shape, align_corners=False), align_corners=False)
        k, soft = r(), F.avg_pool2d(x, 3, 1, 1)
        x = torch.where(k < .25, x * (1 - 2 * k) + soft * 2 * k, x)
        x = torch.where(k > .85, x + (x - soft) * (k - .85) * 5, x)
        x = x * (.65 + .45 * r()) + torch.randn_like(x) * .06 * r() * (r() < .4)
        x = torch.where(r() < .15, x.sign() * x.abs().clamp(min=1e-4) ** (.6 + r()), x)
        return torch.where(r() < .02, -x, x)


def said(out, signs):
    texts = []
    for row in out.argmax(1).cpu().numpy():
        keep = row[(row != np.concatenate([[0], row[:-1]])) & (row > 0)]
        texts.append("".join(signs[c - 1] for c in keep))
    return texts


def judge(net, lines, ids, signs):
    net.eval()
    wrong = total = right = words = 0
    ids = ids[np.argsort(lines.wide[ids])]
    with torch.no_grad():
        for i in range(0, len(ids), 128):
            part = ids[i:i + 128]
            for j, got in zip(part, said(net(lines.take(part, False)), signs)):
                want = lines.text[j]
                wrong += wrong_signs(got, want); total += len(want)
                a, b = want.split(), got.split()
                words += len(a); right += sum(x == y for x, y in zip(a, b)) if len(a) == len(b) else len(set(a) & set(b))
    net.train()
    return f"signs wrong {100 * wrong / total:.2f}%, words right {100 * right / words:.1f}%"


def go_on(net, old, signs):
    """Starts from an older network. It may have known other signs."""
    known = {c: i + 1 for i, c in enumerate(old["chars"])}
    now, w, b = old["net"], net.out.weight.data.cpu() * .3, torch.full((len(signs) + 1,), -3.)
    for i, j in [(0, 0)] + [(i + 1, known[c]) for i, c in enumerate(signs) if c in known]:
        w[i], b[i] = now["out.weight"][j].cpu(), now["out.bias"][j].cpu()
    net.load_state_dict(now | {"out.weight": w, "out.bias": b})


def groups(ids, wide, rng):
    """Lines of about the same length together, in a new order each time."""
    ids, all = ids[rng.permutation(len(ids))], []
    for i in range(0, len(ids), 6400):
        part, j = ids[i:i + 6400], 0
        part = part[np.argsort(wide[part])]
        while j + MANY[-1] <= len(part):
            many = next(m for m in MANY if m == MANY[-1] or m * wide[part[min(j + m, len(part)) - 1]] <= 66000)
            if j + many <= len(part): all.append(part[j:j + many])
            j += many
    rng.shuffle(all)
    return all


def learn(folder, to, minutes, start=None):
    lines, rng = Lines(folder), np.random.RandomState(0)
    count = collections.Counter("".join(lines.text))
    signs = [c for c in sorted(count) if count[c] >= 20]
    number = {c: i + 1 for i, c in enumerate(signs)}
    # The network says one sign for each two dots of width, and needs a gap between two that are the same.
    fits = np.array([w < WIDTHS[-1] and all(c in number for c in t) and len(t) + sum(a == b for a, b in zip(t, t[1:])) <= w // 2
                     for t, w in zip(lines.text, lines.wide)])
    empty, kept_out = np.array([not t for t in lines.text]), lines.page % 40 == 0
    ids = np.where(fits & ~kept_out & (~empty | (rng.rand(len(empty)) < .4)))[0]
    test = rng.permutation(np.where(fits & kept_out)[0])[:2500]
    print(len(ids), "lines to learn from,", len(test), "kept out,", len(signs), "signs", flush=True)
    net = Net(len(signs) + 1)
    if start: go_on(net, torch.load(start, map_location="cpu"), signs)
    net = net.cuda().to(memory_format=torch.channels_last)
    opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=.01, betas=(.9, .98))
    began = told = time.time()
    step = 0
    while True:
        for part in groups(ids, lines.wide, rng):
            done = (time.time() - began) / 60 / minutes
            if done >= 1:
                torch.save(dict(net=net.state_dict(), chars=signs), to)
                return print(step, "steps:", judge(net, lines, test, signs))
            for g in opt.param_groups: g["lr"] = 3e-3 * min(1, (step + 1) / 500) * (.5 + .5 * np.cos(np.pi * done)) + 1e-6
            with torch.autocast("cuda", torch.float16):
                out = net(lines.take(part, True).contiguous(memory_format=torch.channels_last))
            # This loss is much faster on the processor than on the card.
            out = out.float().log_softmax(1).permute(2, 0, 1).cpu()
            want = [lines.text[i] for i in part]
            loss = F.ctc_loss(out, torch.tensor([number[c] for t in want for c in t]), torch.full((len(part),), len(out)),
                              torch.tensor([len(t) for t in want]), zero_infinity=True)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
            opt.step(); step += 1
            if time.time() - told > 60:
                told = time.time()
                print(f"{told - began:.0f} s, {step} steps:", judge(net, lines, test, signs), flush=True)
