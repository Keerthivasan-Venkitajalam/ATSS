"""Train the table mapper, quantise it to int8 and export it.

    python ml/get_assets.py     # surface photographs (CC0)
    python ml/tabletop.py       # compose the training views into ml/data
    python ml/train.py          # train, then export
    python ml/train.py --export # re-export the saved weights without training

Writes core/src/atss/model_data.hpp (for the ESP32), models/table_map.onnx
(for a PC or phone), ml/results/metrics.json and ml/results/parity.bin
(inputs plus the exact int8 logits the C++ engine has to reproduce).
"""
import argparse, json, re, time
from pathlib import Path
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
import tabletop as T
from tabletop import CLASSES, G, OUT

ROOT = Path(__file__).resolve().parent.parent
K = len(CLASSES)


class Net(nn.Module):
    """96x96 RGB in, a 12x12 map of six classes out. Three wide 5x5 layers at the
    end let each cell see most of the view, so a table edge or a cup is judged
    as a whole and not from one 33 mm square."""
    def __init__(s):
        super().__init__()
        def cb(i, o, k, st=1, g=1):
            return [nn.Sequential(nn.Conv2d(i, o, k, st, k // 2, groups=g, bias=False), nn.BatchNorm2d(o), nn.ReLU())]
        def ds(i, o, k=3, st=1): return cb(i, i, k, st, i) + cb(i, o, 1)
        s.f = nn.Sequential(*cb(3, 16, 3, 2), *ds(16, 24), *ds(24, 56, 3, 2), *ds(56, 56), *ds(56, 56), *ds(56, 160, 3, 2),
                            *ds(160, 160, 5), *ds(160, 160, 5), *ds(160, 160, 5))
        s.head = nn.Conv2d(160, K, 1)

    def forward(s, x): return s.head(s.f(x))


def tens(x):
    return (torch.from_numpy(np.array(x)).permute(0, 3, 1, 2).float() - 128) / 128


def soften(x, k):
    """Focus and lens differ from camera to camera. k per picture: 0 as drawn, 1 or 2 softer, below 0 sharper."""
    b = torch.tensor([1., 4., 6., 4., 1.]) / 16; w = (b[:, None] * b)[None, None].repeat(3, 1, 1, 1)
    return (x + k[:, None, None, None] * (F.conv2d(F.pad(x, (2, 2, 2, 2), mode="replicate"), w, groups=3) - x)).clamp(-1, 1)


def fit(net, x, y, epochs, lr, bs=128):
    y = torch.from_numpy(np.array(y)).long(); n = len(x) // bs; w = torch.tensor([1., 1.7, 2., 1.5, 1.5, 1.])
    opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=1e-3)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=epochs * n, pct_start=.2)
    for e in range(epochs):
        net.train(); p = torch.randperm(len(x)); tot = 0; t = time.time()
        for i in range(n):
            j = p[i * bs:(i + 1) * bs].sort().values; a, b = tens(x[j.numpy()]), y[j]
            if torch.rand(1) < .5: a, b = a.flip(3), b.flip(2)  # left and right are alike; near and far are not
            a = soften(a, torch.where(torch.rand(bs) < .6, torch.rand(bs) * 1.6 - .5, torch.zeros(bs)))
            loss = F.cross_entropy(net(a), b, w, ignore_index=255, label_smoothing=.02)
            opt.zero_grad(); loss.backward(); opt.step(); sch.step(); tot += loss.item()
        print(f"epoch {e + 1}/{epochs} loss {tot / n:.4f} {time.time() - t:.0f}s", flush=True)
        torch.save(net.state_dict(), ROOT / "ml/results/table_map.pt")


# ---- int8: symmetric, per-channel weights, zero-point 0 everywhere -----------
def quantise(net, calib):
    net.eval(); layers = []; x = calib; s_in = 1 / 128
    with torch.no_grad():
        for b in net.f:
            c, bn = b[0], b[1]
            g = bn.weight / torch.sqrt(bn.running_var + bn.eps)
            w = (c.weight * g[:, None, None, None]).numpy()
            bias = (bn.bias - bn.running_mean * g).numpy()
            x = b(x)
            s_out = float(np.quantile(x.numpy()[:, :, ::2, ::2], .9998)) / 127
            sw = np.maximum(np.abs(w).reshape(len(w), -1).max(1), 1e-6) / 127
            real = s_in * sw / s_out
            m, e = np.frexp(real)                       # real = m * 2^e, m in [.5, 1)
            mult = np.round(m * 2 ** 31).astype(np.int64); shift = 31 - e
            over = mult == 2 ** 31; mult[over] //= 2; shift[over] -= 1
            layers.append(dict(w=np.round(w / sw[:, None, None, None]).astype(np.int8),
                               b=np.round(bias / (s_in * sw)).astype(np.int32), m=mult.astype(np.int32),
                               sh=shift.astype(np.int32), stride=c.stride[0], k=c.kernel_size[0], dw=c.groups > 1))
            s_in = s_out
        w = net.head.weight.numpy()[:, :, 0, 0]; sw = np.abs(w).max() / 127
        head = dict(w=np.round(w / sw).astype(np.int8), b=np.round(net.head.bias.numpy() / (s_in * sw)).astype(np.int32), scale=float(s_in * sw))
    return layers, head


def qforward(layers, head, x8):
    """Integer reference. x8: N,3,96,96 int8. The C++ engine must match exactly."""
    x = torch.from_numpy(x8.astype(np.float64))
    for l in layers:
        a = F.conv2d(x, torch.from_numpy(l["w"].astype(np.float64)), torch.from_numpy(l["b"].astype(np.float64)),
                     l["stride"], l["k"] // 2, groups=x.shape[1] if l["dw"] else 1).numpy().astype(np.int64)
        m, sh = l["m"].astype(np.int64)[None, :, None, None], l["sh"].astype(np.int64)[None, :, None, None]
        x = torch.from_numpy(np.clip((a * m + (np.int64(1) << (sh - 1))) >> sh, 0, 127).astype(np.float64))
    return np.einsum("nchw,kc->nhwk", x.numpy(), head["w"].astype(np.float64)).astype(np.int64) + head["b"]


def export(layers, head, path):
    out = ["// Generated by ml/train.py. Do not edit.", "#pragma once", "#include <stdint.h>", "namespace atss {", "namespace model {"]
    def arr(t, n, a): out.append(f"static const {t} {n}[{a.size}] = {{{','.join(map(str, a.ravel()))}}};")
    for i, l in enumerate(layers):
        arr("int8_t", f"w{i}", l["w"]); arr("int32_t", f"b{i}", l["b"]); arr("int32_t", f"m{i}", l["m"]); arr("uint8_t", f"s{i}", l["sh"])
    arr("int8_t", "hw", head["w"]); arr("int32_t", "hb", head["b"])
    out.append(f"static const float kLogitScale = {head['scale']:.9g}f;")
    out.append("struct Layer { const int8_t* w; const int32_t* b; const int32_t* m; const uint8_t* s; uint8_t in, out, k, stride; bool dw; };")
    rows = [f"{{w{i},b{i},m{i},s{i},{l['w'].shape[0] if l['dw'] else l['w'].shape[1]},{l['w'].shape[0]},{l['k']},{l['stride']},{'true' if l['dw'] else 'false'}}}" for i, l in enumerate(layers)]
    out.append(f"static const Layer kLayers[{len(rows)}] = {{{','.join(rows)}}};")
    out.append(f"constexpr int kNumLayers = {len(rows)}, kInput = {OUT}, kGrid = {G}, kClasses = {K}, kFeatures = {head['w'].shape[1]};")
    out += ["}  // namespace model", "}  // namespace atss", ""]
    path.write_text("\n".join(out), encoding="utf-8", newline="\n")


def read_model(path=ROOT / "core/src/atss/model_data.hpp"):
    """The int8 network as the robot has it, read back from the C++ header. An earlier one: git show <commit>:core/src/atss/model_data.hpp"""
    t = Path(path).read_text(encoding="utf-8"); A = {n: np.array(v.split(","), np.int64) for n, v in re.findall(r" (\w+)\[\d+\] = \{([-\d,]+)\};", t)}; L = []
    for i, (n_in, n, k, st, dw) in enumerate(re.findall(r"\{w\d+,b\d+,m\d+,s\d+,(\d+),(\d+),(\d+),(\d+),(true|false)\}", t)):
        L.append(dict(w=A[f"w{i}"].reshape(int(n), 1 if dw == "true" else int(n_in), int(k), int(k)), b=A[f"b{i}"], m=A[f"m{i}"], sh=A[f"s{i}"], stride=int(st), k=int(k), dw=dw == "true"))
    return L, dict(w=A["hw"].reshape(K, -1), b=A["hb"], scale=float(re.search(r"kLogitScale = ([-\d.e]+)f", t)[1]))


def score(lg, y, scale):
    """Per-cell scores, plus how often a spotless view is reported spotless."""
    z = lg * scale; z = np.exp(z - z.max(-1, keepdims=True)); z /= z.sum(-1, keepdims=True)
    pred, conf = z.argmax(-1), z.max(-1); ok = y < 255; cm = np.zeros((K, K), int); np.add.at(cm, (y[ok], pred[ok]), 1)
    tp = np.diag(cm); d = lambda a, b: {c: round(float(a[i] / max(1, b[i])), 4) for i, c in enumerate(CLASSES)}
    spotless = (y == 0).all((1, 2)); sure = np.where(conf >= .6, pred, 0)[spotless]
    return dict(views=len(y), cell_accuracy=round(float(tp.sum() / cm.sum()), 4), recall=d(tp, cm.sum(1)), precision=d(tp, cm.sum(0)),
                iou=d(tp, cm.sum(0) + cm.sum(1) - tp), mean_iou=round(float((tp / np.maximum(1, cm.sum(0) + cm.sum(1) - tp)).mean()), 4),
                spotless_views=int(spotless.sum()), spotless_views_with_2_or_more_false_cells=round(float(((sure > 0).sum((1, 2)) >= 2).mean()), 4), confusion=cm.tolist())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--epochs", type=int, default=36); ap.add_argument("--threads", type=int, default=8); ap.add_argument("--export", action="store_true"); a = ap.parse_args()
    torch.manual_seed(0); np.random.seed(0); torch.set_num_threads(a.threads); t0 = time.time(); out = ROOT / "ml/results"; out.mkdir(exist_ok=True)
    load = lambda n: [np.load(ROOT / f"ml/data/{n}_{k}.npy", mmap_mode="r") for k in "xy"]
    X, Y = load("train"); net = Net()
    if a.export: net.load_state_dict(torch.load(out / "table_map.pt"))
    else: fit(net, X, Y, a.epochs, 5e-3)
    net.eval(); L, H = quantise(net, tens(X[:1000]))
    res = dict(parameters=sum(p.numel() for p in net.parameters()), weight_bytes=int(sum(l["w"].size + 4 * l["b"].size + 5 * l["m"].size for l in L) + H["w"].size + 4 * K),
               training_views=len(X), training_data="photographed CC0 surfaces with drawn items, about half of them filled with photographed food and paper; no whole photograph of a real mess", cell_mm=round(400 / G, 1))
    q8 = lambda x: qforward(L, H, (x.astype(np.int16) - 128).astype(np.int8).transpose(0, 3, 1, 2))
    for n in ("seen", "unseen"):
        x, y = load(n); y = np.array(y)
        with torch.no_grad(): fl = torch.cat([net(tens(x[i:i + 250])) for i in range(0, len(x), 250)]).permute(0, 2, 3, 1).numpy()
        lg = np.concatenate([q8(x[i:i + 250]) for i in range(0, len(x), 250)])
        res[n + "_surfaces"] = dict(int8=score(lg, y, H["scale"]), float_mean_iou=score(fl, y, 1.0)["mean_iou"])
    x, y = load("unseen"); y = np.array(y); x = np.concatenate([(soften(tens(x[i:i + 250]), torch.ones(len(x[i:i + 250]))) * 128 + 128).round().clamp(0, 255).byte().permute(0, 2, 3, 1).numpy() for i in range(0, len(x), 250)])
    res["unseen_surfaces_soft_focus"] = dict(int8=score(np.concatenate([q8(x[i:i + 250]) for i in range(0, len(x), 250)]), y, H["scale"]))
    export(L, H, ROOT / "core/src/atss/model_data.hpp")
    A, seen, unseen, floors = T.surfaces(); T.PHOTO = 0; r = np.random.default_rng(4)  # stored in the repository, so nothing from a photographed food
    pk = np.stack([T.sample(r, k, floors, A, True)[0] for k in (seen, unseen) for _ in range(24)]); lg = q8(pk)
    with open(out / "parity.bin", "wb") as f:
        for i in range(len(pk)): f.write(pk[i].tobytes()); f.write(lg[i].astype("<i4").tobytes())
    class App(nn.Module):  # takes ordinary 0..255 RGB, returns probabilities
        def __init__(s): super().__init__(); s.net = net
        def forward(s, image): return torch.softmax(s.net((image.permute(0, 3, 1, 2) - 128) / 128).permute(0, 2, 3, 1), -1)
    (ROOT / "models").mkdir(exist_ok=True)
    torch.onnx.export(App().eval(), torch.zeros(1, OUT, OUT, 3), str(ROOT / "models/table_map.onnx"), input_names=["image"], output_names=["map"], dynamic_axes={"image": {0: "n"}, "map": {0: "n"}}, opset_version=13, dynamo=False)
    json.dump(res, open(out / "metrics.json", "w"), indent=1); print(json.dumps(res), f"\ntotal {time.time() - t0:.0f}s")
