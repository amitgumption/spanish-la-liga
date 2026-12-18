"""Did empty stadiums kill home advantage?

Put the season CSVs from football-data.co.uk in a folder called data/ next to
this script: SP1_1819.csv ... SP1_2223.csv and E0_1819.csv ... E0_2223.csv.
Run:  python home_advantage.py
"""
import glob
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

DATA = Path(__file__).parent / "data"
LEAGUES = {"SP1": "La Liga", "E0": "Premier League"}


def load(code):
    files = sorted(glob.glob(str(DATA / f"{code}_*.csv")))
    # Some files are not UTF-8 (accents in team names), so read as latin-1.
    df = pd.concat([pd.read_csv(f, encoding="latin-1") for f in files], ignore_index=True)
    df = df.dropna(subset=["FTR"]).copy()  # some files end with blank rows
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
    empty = df["Date"].between("2020-06-01", "2021-05-31")
    df["Period"] = np.where(empty, "Empty stadium", "Fans present")
    df["HomePts"] = df["FTR"].map({"H": 3, "D": 1, "A": 0})
    df["AwayPts"] = df["FTR"].map({"H": 0, "D": 1, "A": 3})
    df["PtsDiff"] = df["HomePts"] - df["AwayPts"]
    return df


def summarise(df):
    s = df.groupby("Period").agg(
        matches=("FTR", "size"),
        home_win_pct=("FTR", lambda r: (r == "H").mean() * 100),
        draw_pct=("FTR", lambda r: (r == "D").mean() * 100),
        away_win_pct=("FTR", lambda r: (r == "A").mean() * 100),
        home_pts=("HomePts", "mean"),
        away_pts=("AwayPts", "mean"),
        home_yellows=("HY", "mean"),
        away_yellows=("AY", "mean"),
    )
    s["home_advantage_pts"] = s["home_pts"] - s["away_pts"]
    s["yellow_gap"] = s["away_yellows"] - s["home_yellows"]
    return s


def bootstrap_gap(df, n=10_000, seed=0):
    """How much did home advantage fall, and how sure can we be?
    Resample matches with replacement and get a 95% range for the drop."""
    rng = np.random.default_rng(seed)
    fans = df.loc[df["Period"] == "Fans present", "PtsDiff"].to_numpy()
    empty = df.loc[df["Period"] == "Empty stadium", "PtsDiff"].to_numpy()
    drops = [
        rng.choice(fans, fans.size).mean() - rng.choice(empty, empty.size).mean()
        for _ in range(n)
    ]
    return fans.mean() - empty.mean(), np.percentile(drops, [2.5, 97.5])


PHASES = ["Before\n(to Mar 2020)", "Empty\n(Jun 2020-May 2021)", "Fans back\n(2021-22)", "Normal\n(2022-23)"]


def phase(date):
    """Switch the cause off and on again: before, empty, fans back, normal."""
    if date < pd.Timestamp("2020-06-01"):
        return PHASES[0]
    if date <= pd.Timestamp("2021-05-31"):
        return PHASES[1]
    if date < pd.Timestamp("2022-06-01"):
        return PHASES[2]
    return PHASES[3]


def by_phase(df):
    df = df.assign(Phase=df["Date"].map(phase))
    out = df.groupby("Phase").agg(
        matches=("FTR", "size"),
        home_advantage_pts=("PtsDiff", "mean"),
        home_yellows=("HY", "mean"),
        away_yellows=("AY", "mean"),
    ).reindex(PHASES)
    out["yellow_gap"] = out["away_yellows"] - out["home_yellows"]
    return out


def team(df, name):
    home = df[df["HomeTeam"] == name].groupby("Period")["HomePts"].agg(["size", "mean"])
    away = df[df["AwayTeam"] == name].groupby("Period")["AwayPts"].agg(["size", "mean"])
    out = pd.concat({"home": home, "away": away}, axis=1)
    out.columns = ["home_games", "home_ppg", "away_games", "away_ppg"]
    out["gap"] = out["home_ppg"] - out["away_ppg"]
    return out


def main():
    results, phases = {}, {}
    for code, league in LEAGUES.items():
        df = load(code)
        s = summarise(df)
        drop, (lo, hi) = bootstrap_gap(df)
        results[league] = s
        phases[league] = by_phase(df)
        print(f"\n=== {league} ===")
        print(s.round(2).T)
        print(f"Drop in home advantage (pts/game): {drop:.2f}  95% range {lo:.2f} to {hi:.2f}")
        print("  -> range includes 0, so it could be chance" if lo <= 0 <= hi
              else "  -> range excludes 0, unlikely to be chance alone")
        print("\nDid it come back when fans returned?")
        print(phases[league].rename(index=lambda i: i.replace("\n", " ")).round(2))
        if league == "La Liga":
            print("\nReal Madrid:")
            print(team(df, "Real Madrid").round(2))

    # Chart: home advantage by period, one pair of bars per league
    order = ["Fans present", "Empty stadium"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    x = np.arange(len(results))
    for i, period in enumerate(order):
        vals = [results[l].loc[period, "home_advantage_pts"] for l in results]
        bars = ax.bar(x + (i - 0.5) * 0.38, vals, 0.38, label=period,
                      color=["#2b6cb0", "#a0aec0"][i])
        ax.bar_label(bars, fmt="%.2f", padding=3)
    ax.set_xticks(x, list(results))
    ax.set_ylabel("Home minus away points per game")
    ax.set_title("Home advantage with and without fans, 2018-19 to 2022-23")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(Path(__file__).parent / "home_advantage.png", dpi=200)

    # Chart 2: switch the crowd off, then on again
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for (league, t), color, dy in zip(phases.items(), ["#2b6cb0", "#c05621"], [-16, 8]):
        ax.plot(PHASES, t["home_advantage_pts"], marker="o", color=color, label=league)
        for x, y in enumerate(t["home_advantage_pts"]):
            ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, dy),
                        ha="center", color=color)
    ax.axvspan(0.5, 1.5, color="#edf2f7", zorder=0)
    ax.set_ylim(0, 0.75)
    ax.set_ylabel("Home minus away points per game")
    ax.set_title("Home advantage fell without fans and came back with them")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(Path(__file__).parent / "home_advantage_phases.png", dpi=200)
    print("\nCharts saved to home_advantage.png and home_advantage_phases.png")


if __name__ == "__main__":
    main()
