"""Two admissible within-week price paths and the panel-wide breach bounds."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter


def plot(rows, checks, destination):
    example = max(checks, key=lambda r: float(r["within_week_upper_pct"])
                  - float(r["within_week_lower_pct"]))
    o, h, l, c = [example[k + "_cents"] / 100 for k in ("open", "high", "low", "close")]
    low, high = [float(example[f"within_week_{x}_pct"]) for x in ("lower", "upper")]
    dates = [r["weeks"] for r in rows]
    lower = [r["certain"]/r["windows"] for r in rows]
    upper = [1-r["excluded"]/r["windows"] for r in rows]
    baseline = [r["baseline_breaches"]/r["windows"] for r in rows]
    navy, teal, rust, slate = "#142F45", "#007669", "#B94626", "#496174"
    style = {"font.size": 10.5, "text.color": navy, "xtick.color": slate, "ytick.color": slate}
    with plt.rc_context(style):
        fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 6.15),
                                   gridspec_kw={"width_ratios": [1, 1.12]})
        fig.subplots_adjust(left=.085, right=.965, top=.696, bottom=.274, wspace=.235)
        fig.text(.045, .893, "How much drawdown can weekly prices reveal?",
                 fontsize=21, weight="bold")
        fig.text(.045, .816, "UCI Dow Jones Index    /    30 stocks    /    25 weekly bars per stock"
                 "    /    January to June 2011", color=slate, fontsize=11.5)
        for ax in (a, b):
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=8)
            ax.set_axisbelow(True)
            ax.grid(axis="y", color="#DCE6EB", lw=.8)
        a.set_title(f"A    {example['symbol']}  ·  Week ending {example['week_end']}",
                    loc="left", pad=16, color=navy, weight="bold", fontsize=12)
        a.plot([o, l, h, c], "o-", color=teal, lw=2.7, ms=7, label=f"Low first   {low:.2f}%")
        a.plot([o, h, l, c], "o--", color=rust, lw=2.3, ms=6, label=f"High first   {high:.2f}%")
        a.scatter([0, 3], [o, c], color=navy, s=56, zorder=4)
        a.set_xlim(-.22, 3.22)
        a.set_ylim(l - .18*(h-l), h + .18*(h-l))
        a.set_xticks(range(4), ["Open", "First\nextreme", "Second\nextreme", "Close"])
        a.yaxis.set_major_formatter(StrMethodFormatter("${x:.2f}"))
        a.legend(loc="upper center", bbox_to_anchor=(.5, -.24), frameon=False, ncol=2,
                 fontsize=9.7, handlelength=2.2, columnspacing=1.7)
        b.set_title("B    Share of windows reaching a 5% drawdown", loc="left", pad=16,
                    color=navy, fontsize=12, weight="bold")
        b.fill_between(dates, lower, upper, color="#96D6C9", alpha=.8, label="OHLC bounds")
        b.plot(dates, lower, color=teal, lw=1.7)
        b.plot(dates, upper, color=teal, lw=1.7)
        b.plot(dates, baseline, color=navy, lw=2.3, label="First open and closes")
        b.axvline(4, lw=1, color=slate, linestyle=":")
        b.scatter([4]*3, [upper[3], lower[3], baseline[3]], zorder=5, s=35,
                  color=[teal, teal, navy], edgecolor="white", linewidth=.8)
        b.set_xticks([1, 4, 8, 12, 16, 20, 25])
        b.set(xlim=(.65, 25.35), ylim=(0, 1.045))
        b.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        b.set_xlabel("Window length in weeks", labelpad=7, color=slate, fontsize=10)
        b.legend(loc="upper center", bbox_to_anchor=(.5, -.24), ncol=2, frameon=False,
                 fontsize=9.7, columnspacing=1.7)
        fig.text(.045, .047, "Panel A shows possible paths consistent with one bar. "
                 "Panel B counts overlapping windows. The shaded range reflects unknown price order.",
                 color=slate, fontsize=9.6)
        fig.savefig(destination, dpi=150, metadata={"Software": "barbounds"})
        plt.close(fig)
