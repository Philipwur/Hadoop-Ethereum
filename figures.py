"""Figures for the README, drawn from the 2022 job outputs in results_2022/.

activity   (a) transactions per month
           (b) mean value of a transaction per month, in ether, on a log axis
top10      (a) the ten contracts that received the most ether
           (b) the ten miners with the largest total block size
gas        (a) mean gas price per month, in Gwei, on a log axis
           (b) mean block size per month
           (c) mean gas used per block per month
fork       daily figures for February and March 2019, with the Constantinople fork marked
           (a) transactions per day
           (b) total gas per day
           (c) mean gas price per day

Reads  results_2022/*.txt
Writes figures/<name>.pdf and figures/<name>.png
Run:   python figures.py
"""
import json
import re
from datetime import date
from pathlib import Path

import numpy as np

import figstyle as fs

HERE = Path(__file__).resolve().parent
RESULTS, OUT = HERE / "results_2022", HERE / "figures"

WEI_PER_ETHER = 1e18
WEI_PER_GWEI = 1e9
FORK_DAY = date(2019, 2, 28)                 # Constantinople went live on 28 February 2019
C_SERIES, C_TOP = fs.INK, fs.ORANGE


def read(name):
    """Key and value of every line of a job output. Most files use a tab, one uses spaces."""
    rows = []
    for line in (RESULTS / f"{name}.txt").read_text().splitlines():
        found = re.match(r'(\[.*?\]|".*?")\s+(.+)', line)
        if found:
            rows.append((json.loads(found.group(1)), json.loads(found.group(2))))
    return rows


def monthly(name, keep_from=2015):
    """Rows keyed by [year, month], sorted, as (decimal year, value). Drops the genesis block,
    which carries the timestamp zero and so lands in January 1970."""
    rows = sorted((int(y), int(m), v) for (y, m), v in read(name) if int(y) >= keep_from)
    return np.array([y + (m - 0.5) / 12 for y, m, _ in rows]), [v for _, _, v in rows]


def year_axis(ax, labelled=(2016, 2017, 2018, 2019)):
    ax.set_xlim(2015.5, 2019.6)
    ax.set_xticks(labelled)
    ax.set_xticks([y for y in (2016, 2017, 2018, 2019) if y not in labelled], minor=True)
    ax.set_xlabel("Year")


def short(address):
    return f"{address[:6]}…{address[-4:]}"


def activity():
    # The 2022 output of the first job has its keys as [month, two-digit year].
    rows = sorted((2000 + int(y), int(m), n) for (m, y), n in read("a1_transactions_per_month"))
    t_count = np.array([y + (m - 0.5) / 12 for y, m, _ in rows])
    count = np.array([n for _, _, n in rows]) / 1e6
    t_value, value = monthly("a2_mean_value_per_month")
    value = np.array(value) / WEI_PER_ETHER

    fig, (a, b) = fs.figure(fs.TEXT_WIDTH_MM, 52, ncols=2)
    a.plot(t_count, count, color=C_SERIES)
    a.set_ylim(0, 37)
    a.set_yticks([0, 10, 20, 30])
    a.set_ylabel("Transactions (millions)")

    b.plot(t_value, value, color=C_SERIES)
    b.set_yscale("log")
    b.set_ylim(1.5, 700)
    fs.plain_log_axis(b.yaxis, [2, 10, 100, 500])
    b.set_ylabel("Mean value (ether)")

    for ax in (a, b):
        year_axis(ax)
    fs.letters((a, b))
    fig.tight_layout(pad=0.4, w_pad=1.4)
    fs.save(fig, OUT / "activity")

    peak = int(np.argmax(count))
    print(f"activity: {len(rows)} months, {count.sum():.1f} million transactions, "
          f"peak {count[peak]:.1f} million in {rows[peak][1]:02d}/{rows[peak][0]}, "
          f"mean value {value.max():.0f} to {value.min():.1f} ether")


def bars(ax, labels, values, xlabel, ticks):
    """Horizontal bars, largest on top, the first one in the accent colour."""
    position = np.arange(len(values))[::-1]
    ax.barh(position, values, height=0.68, color=[C_TOP] + [fs.PALE] * (len(values) - 1))
    ax.set_yticks(position)
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.7, len(values) - 0.3)
    ax.set_xticks(ticks)
    ax.set_xlim(0, max(max(values), ticks[-1]) * 1.06)
    ax.set_xlabel(xlabel)


def top10():
    contracts = read("b3_top10_contracts")
    miners = read("c2_top10_miners")

    fig, (a, b) = fs.figure(fs.TEXT_WIDTH_MM, 60, ncols=2)
    bars(a, [short(k) for k, _ in contracts], [v / WEI_PER_ETHER / 1e6 for _, v in contracts],
         "Ether received (millions)", [0, 20, 40, 60, 80])
    bars(b, [short(k) for k, _ in miners], [v / 1e9 for _, v in miners],
         "Total size of mined blocks (GB)", [0, 5, 10, 15, 20, 25])
    fs.letters((a, b))
    fig.tight_layout(pad=0.4, w_pad=1.4)
    fs.save(fig, OUT / "top10")

    print(f"top10: first contract {contracts[0][1] / WEI_PER_ETHER / 1e6:.1f} million ether, "
          f"second {contracts[1][1] / WEI_PER_ETHER / 1e6:.1f}. "
          f"First miner {miners[0][1] / 1e9:.1f} GB, second {miners[1][1] / 1e9:.1f} GB")


def gas():
    t_price, price = monthly("d_gas1_mean_gas_price_per_month")
    t_block, block = monthly("d_gas2_block_size_and_gas_per_month")
    price = np.array(price) / WEI_PER_GWEI
    size = np.array([s for s, _ in block]) / 1e3
    used = np.array([g for _, g in block]) / 1e6

    fig, (a, b, c) = fs.figure(fs.TEXT_WIDTH_MM, 48, ncols=3)
    a.plot(t_price, price, color=C_SERIES)
    a.set_yscale("log")
    a.set_ylim(8, 250)
    fs.plain_log_axis(a.yaxis, [10, 20, 50, 100, 200])
    a.set_ylabel("Mean gas price (Gwei)")

    b.plot(t_block, size, color=C_SERIES)
    b.set_ylim(0, 32)
    b.set_yticks([0, 10, 20, 30])
    b.set_ylabel("Mean block size (kB)")

    c.plot(t_block, used, color=C_SERIES)
    c.set_ylim(0, 8.5)
    c.set_yticks([0, 2, 4, 6, 8])
    c.set_ylabel("Gas per block (millions)")

    for ax in (a, b, c):
        year_axis(ax, labelled=(2016, 2018))
    fs.letters((a, b, c))
    fig.tight_layout(pad=0.4, w_pad=1.2)
    fs.save(fig, OUT / "gas")

    print(f"gas: price {price[0]:.0f} Gwei at the start, {price[-1]:.0f} at the end. "
          f"Block size {size[0]:.2f} to {size.max():.1f} kB, last {size[-1]:.1f}. "
          f"Gas used up to {used.max():.2f} million, last {used[-1]:.2f}")


def fork():
    rows = sorted((date(int(y), int(m), int(d)), v) for (y, m, d), v in read("d_fork_daily_gas"))
    start = rows[0][0]
    day = np.array([(when - start).days for when, _ in rows])
    total_gas = np.array([v[0] for _, v in rows]) / 1e9
    price = np.array([v[1] for _, v in rows]) / WEI_PER_GWEI
    count = np.array([v[2] for _, v in rows]) / 1e3
    fork_at = (FORK_DAY - start).days

    fig, (a, b, c) = fs.figure(fs.TEXT_WIDTH_MM, 48, ncols=3)
    a.plot(day, count, color=C_SERIES)
    a.set_ylim(0, 800)
    a.set_yticks([0, 200, 400, 600, 800])
    a.set_ylabel("Transactions (thousands)")

    b.plot(day, total_gas, color=C_SERIES)
    b.set_ylim(0, 200)
    b.set_yticks([0, 50, 100, 150, 200])
    b.set_ylabel("Gas (billions)")

    c.plot(day, price, color=C_SERIES)
    c.set_yscale("log")                      # two days have a mean far above the rest
    c.set_ylim(8, 500)
    fs.plain_log_axis(c.yaxis, [10, 20, 50, 100, 200])
    c.set_ylabel("Mean gas price (Gwei)")

    ticks = [date(2019, 2, 1), date(2019, 3, 1), date(2019, 3, 31)]
    for ax in (a, b, c):
        ax.axvline(fork_at, color=fs.RULE, lw=0.9, ls="--", zorder=0)
        ax.set_xlim(-2, len(day) + 1)
        ax.set_xticks([(when - start).days for when in ticks])
        ax.set_xticklabels([f"{when.day} {when:%b}" for when in ticks])
        ax.set_xlabel("Day in 2019")
    a.text(fork_at - 1.5, 0.06, "Fork", ha="right", fontsize=8.5, color=fs.MUTED,
           transform=a.get_xaxis_transform())
    fs.letters((a, b, c))
    fig.tight_layout(pad=0.4, w_pad=1.2)
    fs.save(fig, OUT / "fork")

    before, after = day < fork_at, day >= fork_at
    print(f"fork: {len(rows)} days. Per day, before and after: "
          f"transactions {count[before].mean():.0f} and {count[after].mean():.0f} thousand, "
          f"gas {total_gas[before].mean():.0f} and {total_gas[after].mean():.0f} billion, "
          f"median of the daily mean gas price {np.median(price[before]):.1f} and "
          f"{np.median(price[after]):.1f} Gwei")


if __name__ == "__main__":
    fs.style()
    activity()
    top10()
    gas()
    fork()
