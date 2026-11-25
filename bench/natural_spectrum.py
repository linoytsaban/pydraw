"""Spectrum check: radially averaged power spectra of renders (log P vs log f) against the 1/f^2 natural-image law.
    python bench/natural_spectrum.py A B [C ...]   (folders under out/wave11_natural/)
Writes out/wave11_natural/spectrum_<A>_<B>.png and prints per-folder slopes (full fit + low/mid/high bands)."""
import sys, os, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from pydraw3d.natural import spectrum, band_slopes   # noqa: E402

OUT = os.path.join(ROOT, "out", "wave11_natural")


def grad_kurt(a):
    """kurtosis of horizontal+vertical luminance derivatives (natural images: heavy-tailed, ~10-20; Gaussian = 3)"""
    g = np.concatenate([np.diff(a, axis=0).ravel(), np.diff(a, axis=1).ravel()])
    g = g - g.mean()
    return float((g ** 4).mean() / (g ** 2).mean() ** 2)


def main(names):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(12, 5))
    cols = ["#888888", "#d0542c", "#2c7fb8", "#41ab5d"]
    rows = []
    for c, nm in zip(cols, names):
        fs = sorted(glob.glob(os.path.join(OUT, nm, "*.png")))
        Ps, sl, bs = [], [], []
        for fn in fs:
            f, p, s = spectrum(np.asarray(Image.open(fn).convert("RGB")))
            Ps.append(np.log10(p))
            sl.append(s)
            a = np.asarray(Image.open(fn).convert("RGB"), float) @ np.array([.299, .587, .114]) / 255
            bs.append(band_slopes(a)[1] + [grad_kurt(a)])
        mP = np.mean(Ps, 0)
        axs[0].plot(np.log10(f), mP, color=c, label="%s (fit slope %.2f)" % (nm, np.mean(sl)))
        # residual vs the 1/f^2 line anchored at the low-frequency end (f = 4/N)
        i0 = 3
        ref = mP[i0] - 2 * (np.log10(f) - np.log10(f[i0]))
        axs[1].plot(np.log10(f), mP - ref, color=c, label=nm)
        bs = np.array(bs)
        rows.append((nm, np.mean(sl), np.std(sl), bs.mean(0)))
    f0 = f[3]
    axs[0].plot(np.log10(f), mP[3] - 2 * (np.log10(f) - np.log10(f0)) + .3, "k--", lw=1, label="1/f^2 reference")
    axs[0].set_xlabel("log10 spatial frequency (cycles / pixel)")
    axs[0].set_ylabel("log10 power (luminance)")
    axs[0].set_title("Mean radial power spectrum, %d renders" % len(fs))
    axs[0].legend(fontsize=8)
    axs[1].axhline(0, color="k", ls="--", lw=1)
    axs[1].set_xlabel("log10 spatial frequency (cycles / pixel)")
    axs[1].set_ylabel("log10 P - 1/f^2 line (anchored at f=4/N)")
    axs[1].set_title("Deviation from 1/f^2 (below 0 = too smooth)")
    axs[1].legend(fontsize=8)
    fig.tight_layout()
    fn = os.path.join(OUT, "spectrum_%s.png" % "_".join(names))
    fig.savefig(fn, dpi=90)
    for nm, m, s, b in rows:
        print("%-10s slope %.2f +- %.2f   bands low/mid/high %.2f %.2f %.2f   gradient kurtosis %.1f" % (nm, m, s, *b))
    print(fn)


if __name__ == "__main__":
    main(sys.argv[1:])
