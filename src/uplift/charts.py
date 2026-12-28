"""Draw charts from saved results. Run with `make charts`."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from uplift import config

INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, GRAY = "#257de0", "#f47230", "#00b894", "#8a8a8a"
NOTE = "Hillstrom email test, 2008. 31,999 development customers, not the final test. Lines show 95% intervals."

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 11, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
})


def finish(fig, title, subtitle, name, note=NOTE):
    fig.text(0.02, 0.965, title, fontsize=15, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitle, fontsize=11, color=SOFT, va="top")
    fig.text(0.02, 0.015, note, fontsize=8.5, color=SOFT, va="bottom")
    fig.savefig(config.RESULTS_DIR / name, dpi=200, facecolor="white")
    plt.close(fig)


def who_responds(levels, title, name, note=NOTE):
    """`levels` holds the lift of each email for each kind of customer."""
    kinds = [("men's only", "Men's items only"), ("women's only", "Women's items only"), ("both", "Both")]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    fig.subplots_adjust(left=0.27, right=0.95, top=0.75, bottom=0.17)
    for row, (key, _) in enumerate(kinds):
        for contrast, color, shift in (("men's vs none", BLUE, -0.15), ("women's vs none", ORANGE, 0.15)):
            q = levels[key][contrast]
            ax.plot([q["low"] * 1000, q["high"] * 1000], [row + shift] * 2, color=color, lw=2, solid_capstyle="round")
            ax.plot(q["diff"] * 1000, row + shift, "o", ms=9, color=color, mec="white", mew=1.5,
                    label=contrast.replace(" vs none", " email").capitalize() if row == 0 else None)
            ax.text(q["high"] * 1000 + 3, row + shift, f"{q['diff'] * 1000:.0f}", va="center", fontsize=10.5)
    ax.axvline(0, color=SOFT, lw=1)
    labels = [f"{label}\n{levels[key]['customers']:,} customers" for key, label in kinds]
    ax.set_yticks(range(3), labels, color=INK)
    ax.set_ylim(2.5, -0.5), ax.set_xlim(-10, 200)
    ax.grid(axis="x", color=GRID)
    ax.set_xlabel("Extra visits per 1,000 customers, compared with no email")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.26, 0.85), ncols=2, frameon=False)
    finish(fig, title, "Extra visits from each email, by what the customer bought before", name, note)


def gain_by_volume(r):
    lines = [(r["chosen"], "Uplift model", BLUE, "-", "o"), ("likely visitors, LightGBM", "Likely visitors model", ORANGE, "-", "s"),
             ("simple rule", "Simple rule: match past purchases", AQUA, "-", "D"), ("random pick, men's", "Men's email at random", GRAY, "--", "^")]
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.subplots_adjust(left=0.09, right=0.96, top=0.70, bottom=0.17)
    for i, (key, label, color, style, marker) in enumerate(lines):
        g = sorted((g for g in r["gains"] if g["method"] == key and g["outcome"] == "visit"), key=lambda g: g["volume"])
        x = [v["volume"] * 100 + (i - 1.5) * 1.1 for v in g]
        y = [v["value"] * 1000 for v in g]
        ax.vlines(x, [v["low"] * 1000 for v in g], [v["high"] * 1000 for v in g], color=color, lw=1.5)
        ax.plot(x, y, style, color=color, lw=2, marker=marker, ms=7, mec="white", mew=1, label=label)
    ax.set_xticks([10, 30, 50, 100], ["10%", "30%", "50%", "100%"])
    ax.set_ylim(0, 85), ax.grid(axis="y", color=GRID)
    ax.set_xlabel("Share of customers emailed"), ax.set_ylabel("Extra visits per 1,000 customers")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.08, 0.85), ncols=2, frameon=False)
    finish(fig, "The uplift model did not beat simpler choices",
           "Extra visits compared with sending no email, by how many customers are emailed", "phase3-gain-by-volume.png")


def predicted_and_real(r):
    fig, axes = plt.subplots(1, 2, figsize=(8, 4.8), sharey=True)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.72, bottom=0.19, wspace=0.1)
    for ax, contrast, title in zip(axes, ("men's vs none", "women's vs none"), ("Men's email", "Women's email")):
        fifths = r["calibration"][r["chosen"]][contrast]["fifths"]
        x = range(1, 6)
        ax.vlines(x, [q["low"] * 1000 for q in fifths], [q["high"] * 1000 for q in fifths], color=BLUE, lw=2)
        ax.plot(x, [q["diff"] * 1000 for q in fifths], "o", color=BLUE, ms=9, mec="white", mew=1.5, label="What happened")
        ax.plot(x, [q["predicted"] * 1000 for q in fifths], "D", color=ORANGE, ms=7, mec="white", mew=1, label="What the model predicted")
        ax.axhline(0, color=SOFT, lw=1), ax.grid(axis="y", color=GRID)
        ax.set_title(title, fontsize=12, loc="left"), ax.set_xticks(x, ["Lowest", "2", "3", "4", "Highest"])
    axes[0].set_ylabel("Extra visits per 1,000 customers")
    fig.supxlabel("Customers in fifths, by predicted extra visits", fontsize=11, color=SOFT, y=0.065)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.08, 0.865), ncols=2, frameon=False)
    finish(fig, "The model could not tell who responds most to the men's email",
           "Predicted and real extra visits, compared with no email", "phase3-predicted-and-real.png")


FINAL_NOTE = "Hillstrom email test, 2008. 32,001 held-back customers, scored once. Lines show 95% intervals."


def final_result(phase3, final):
    """The chosen uplift model against the men's email for everyone, in both halves."""
    practice = next(h for h in phase3["head_to_head"] if h["versus"] == "random pick, men's"
                    and h["volume"] == 1.0 and h["outcome"] == "visit")
    rows = [("Practice\n(development customers)", practice, GRAY), ("Final test\n(held-back customers)", final["main"]["visit"], BLUE)]
    fig, ax = plt.subplots(figsize=(8, 3.9))
    fig.subplots_adjust(left=0.27, right=0.95, top=0.72, bottom=0.24)
    for i, (_, g, color) in enumerate(rows):
        ax.plot([g["low"] * 1000, g["high"] * 1000], [i, i], color=color, lw=3, solid_capstyle="round")
        ax.plot(g["value"] * 1000, i, "o", ms=11, color=color, mec="white", mew=1.5)
        ax.text(g["value"] * 1000, i - 0.2, f"{g['value'] * 1000:+.1f}".replace("-", "\u2212"), ha="center", va="bottom", fontsize=11)
    ax.axvline(0, color=SOFT, lw=1)
    ax.set_yticks([0, 1], [r[0] for r in rows], color=INK)
    ax.set_ylim(1.5, -0.6), ax.set_xlim(-12, 12), ax.grid(axis="x", color=GRID)
    ax.set_xlabel("Extra visits per 1,000 customers")
    ax.text(-11.8, -0.62, "Men's email to all is better", color=SOFT, fontsize=10, va="bottom")
    ax.text(11.8, -0.62, "Uplift model is better", color=SOFT, fontsize=10, ha="right", va="bottom")
    finish(fig, "The final test could not tell the two apart", "Uplift model compared with sending everyone the men's email",
           "final-test-main.png", "Hillstrom email test, 2008. The final test used 32,001 customers, scored once. Lines show 95% intervals.")


def sample_size(scale):
    """Share of extra visits captured as the training data grows. The marks span all repeats."""
    lines = [("likely visitors, LightGBM", "Likely visitors model", ORANGE, "s"), ("two-model, logistic", "Uplift: two-model, logistic", BLUE, "o"),
             ("X-learner, LightGBM", "Uplift: X-learner, LightGBM", AQUA, "D")]
    fig, axes = plt.subplots(1, 2, figsize=(9, 5.2), sharey=True)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.70, bottom=0.21, wspace=0.08)
    for ax, volume, title in zip(axes, (0.3, 0.1), ("Show the ad to 30% (main test)", "Show the ad to 10%")):
        for i, (method, label, color, marker) in enumerate(lines):
            g = sorted((r for r in scale["summary"] if (r["weighting"], r["volume"], r["method"], r["versus"])
                        == ("weighted", volume, method, "nobody")), key=lambda r: r["size"])
            x = [r["size"] * 1.07 ** (i - 1) for r in g]
            ax.vlines(x, [r["worst_repeat"] * 100 for r in g], [r["best_repeat"] * 100 for r in g], color=color, lw=1.5)
            ax.plot(x, [r["captured"] * 100 for r in g], color=color, lw=2, marker=marker, ms=7, mec="white", mew=1, label=label)
        ax.set_xscale("log"), ax.minorticks_off()
        ax.set_xticks([1e4, 3e4, 1e5, 3e5, 1e6, 3e6], ["10K", "30K", "100K", "300K", "1M", "3M"])
        ax.set_title(title, fontsize=12, loc="left"), ax.grid(axis="y", color=GRID), ax.set_ylim(0, 100)
    axes[0].set_ylabel("Share of all extra visits captured, %")
    fig.supxlabel("People in the training data", fontsize=11, color=SOFT, y=0.09)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.07, 0.86), ncols=3, frameon=False, fontsize=10)
    finish(fig, "Uplift models needed a lot of data, and paid off only for small groups", "Average result by training size. Vertical lines show the best and worst repeat.",
           "scale-sample-size.png", "Data: Criteo uplift v2.1 (Diemert and others, 2018), CC BY-NC-SA 4.0. Sampling was changed by Criteo, "
           "so this does not show how well the ads worked.\nScored on 4 million test rows. Error from the test rows is not drawn.")


def main():
    read = lambda name: json.loads((config.RESULTS_DIR / f"{name}.json").read_text())
    phase3, final = read("phase3"), read("final-test")
    by_contrast = phase3["who_responds"]["bought before"]
    levels = {k: {c: by_contrast[c]["levels"][k] for c in by_contrast} | {"customers": by_contrast["men's vs none"]["levels"][k]["customers"]}
              for k in ("men's only", "women's only", "both")}
    who_responds(levels, "The men's email worked for every group", "phase3-who-responds.png")
    gain_by_volume(phase3), predicted_and_real(phase3)
    final_result(phase3, final)
    who_responds(final["lift_by_kind"], "The men's email worked for every group", "final-test-who-responds.png", FINAL_NOTE)
    sample_size(read("scale"))


if __name__ == "__main__":
    main()
