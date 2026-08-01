#!/usr/bin/env python3
"""
lacrosse_ground_truth.py
========================
Extracts the 2026 Syracuse Women's Lacrosse cumulative statistics PDF and
computes a descriptive-statistics answer for each of six benchmark prompts.

The PDF is the ground truth. Nothing is hardcoded: every figure printed below
is derived from the file passed on the command line.

Usage
-----
    pip install pdfplumber
    python lacrosse_ground_truth.py cume.pdf
    python lacrosse_ground_truth.py cume.pdf --question 3
    python lacrosse_ground_truth.py cume.pdf --json results.json
    python lacrosse_ground_truth.py cume.pdf --dump-lines    # parser debugging

Questions
---------
    Q1  How many games did this team play this season?
    Q2  Which player scored the most goals?
    Q3  What was the team's average margin of victory in wins?
    Q4  Which game had the highest combined score?
    Q5  Who would you classify as the top performer this season?
    Q6  What was the team's most and least dominated quarter?
    Q7  Who would you give the fair play award to, and how would you judge
        that metric?
    Q8  Offense or defense to win two more games, and which one player?

Structure
---------
    Extraction   : words -> rows -> left/right column lines
    Parsing      : parse_games, parse_players, parse_goalies,
                   parse_period_tables, parse_team_stats
    Integrity    : check_integrity compares parsed rows against the PDF's own
                   totals rows, so a silent extraction failure surfaces as a
                   mismatch rather than a wrong answer
    Questions    : q1..q6, one function each, each returning a dict and
                   printing a descriptive block

No expected answers are embedded and no comparison against any model output is
performed. This script only reports what the PDF says.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import statistics as st
import sys
from collections import defaultdict

try:
    import pdfplumber
except ImportError:
    sys.exit("pdfplumber is required:  pip install pdfplumber")


# ===========================================================================
# EXTRACTION
# ===========================================================================
# The report is laid out in two columns. Everything schedule- and
# team-statistics-related sits on the left; the player, goalie and by-period
# tables sit on the right. Plain text extraction interleaves the two, which is
# why this works from word coordinates instead.
COLUMN_SPLIT_X = 215.0   # points from the left edge
ROW_TOLERANCE = 2.0      # words within this vertical band are the same row


def extract_lines(pdf_path: str) -> tuple[list[str], list[str], list[tuple]]:
    """
    Return (left_column_lines, right_column_lines, raw_rows).

    Words are bucketed into rows by their vertical position, then each row is
    split at COLUMN_SPLIT_X and re-joined left-to-right. raw_rows is kept for
    --dump-lines so a parse failure can be diagnosed against the source.
    """
    words = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words.extend(page.extract_words())

    buckets: dict[int, list[dict]] = defaultdict(list)
    for w in words:
        buckets[round(w["top"] / ROW_TOLERANCE)].append(w)

    left, right, raw = [], [], []
    for key in sorted(buckets):
        row = sorted(buckets[key], key=lambda w: w["x0"])
        top = min(w["top"] for w in row)
        l = " ".join(w["text"] for w in row if w["x0"] < COLUMN_SPLIT_X)
        r = " ".join(w["text"] for w in row if w["x0"] >= COLUMN_SPLIT_X)
        if l.strip():
            left.append(l.strip())
        if r.strip():
            right.append(r.strip())
        raw.append((round(top, 1), l.strip(), r.strip()))
    return left, right, raw


# ===========================================================================
# PARSING
# ===========================================================================
GAME_RE = re.compile(
    r"^(\d{1,2}/\d{1,2}/\d{2,4})\s+"      # date
    r"(.+?)\s+"                            # opponent
    r"\b([WL])\b\s+"                       # result
    r"(\d{1,3})-(\d{1,3})"                 # score for-against
    r"(?:\s+([\d,]+))?\s*$"                # attendance, often wrapped
)

# 11 trailing integers: GP G A PTS SH GW GB DC TO CT FOULS
PLAYER_RE = re.compile(r"^(\S+)\s+(.+?)\s+((?:-?\d+\s+){10}-?\d+)\s*$")
TOTALS_RE = re.compile(r"^(Totals|Opponents)\s+((?:-?\d+\s+){10}-?\d+)\s*$")

GOALIE_RE = re.compile(
    r"^(\S+)\s+(.+?)\s+(\d+)\s+(\d+:\d{2})\s+(\d+)\s+"
    r"([\d.]+)\s+(\d+)\s+(\.?\d+)\s+(\d+-\d+-\d+)\s*$"
)
# The goalie block's own Totals / Opponents rows carry no jersey number and no
# name, so GOALIE_RE cannot match them. They are needed: the stated Totals GP is
# the figure that visibly disagrees with the schedule.
GOALIE_AGG_RE = re.compile(
    r"^(Totals|Opponents)\s+(\d+)\s+(\d+:\d{2})\s+(\d+)\s+"
    r"([\d.]+)\s+(\d+)\s+(\.?\d+)\s+(\d+-\d+-\d+)\s*$"
)

PERIOD_HEADER_RE = re.compile(
    r"^(Goals by Period|Saves by Period|Shots by Period|Shot on Goal)\b", re.I
)
PERIOD_ROW_RE = re.compile(r"^(Syracuse|Opponents)\s+((?:-?\d+\s+){8}-?\d+)\s*$")

PLAYER_FIELDS = ["gp", "g", "a", "pts", "sh", "gw", "gb", "dc", "to", "ct", "fouls"]
NON_PLAYER_ROWS = {"totals", "opponents", "team"}


def parse_games(left: list[str]) -> list[dict]:
    """
    One record per scheduled game.

    site is inferred from the opponent string the report itself uses:
    'at X' is away, 'vs X' is neutral, an all-caps name with no prefix is home.
    Attendance is captured when it lands on the same row but is not relied on
    anywhere: the column wraps mid-number in this layout ('2,47' / '7').
    """
    games = []
    for line in left:
        m = GAME_RE.match(line)
        if not m:
            continue
        date, opp, res, gf, ga, att = m.groups()
        opp = opp.strip()
        low = opp.lower()
        if low.startswith("at "):
            site, name = "away", opp[3:]
        elif low.startswith("vs "):
            site, name = "neutral", opp[3:]
        else:
            site, name = "home", opp
        games.append({
            "date": date,
            "opponent": name.strip(),
            "opponent_raw": opp,
            "site": site,
            "result": res,
            "goals_for": int(gf),
            "goals_against": int(ga),
            "margin": int(gf) - int(ga),
            "combined": int(gf) + int(ga),
            "attendance_raw": att,
        })
    return games


def parse_players(right: list[str]) -> tuple[list[dict], dict, dict]:
    """
    Return (players, team_totals_row, opponent_totals_row).

    The Totals and Opponents rows are separated out because they are aggregates,
    not people, and including them in any leaderboard would rank the team first.
    """
    players, totals, opps = [], {}, {}
    for line in right:
        mt = TOTALS_RE.match(line)
        if mt:
            label, nums = mt.groups()
            rec = dict(zip(PLAYER_FIELDS, [int(v) for v in nums.split()]))
            if label.lower() == "totals":
                totals = rec
            else:
                opps = rec
            continue

        m = PLAYER_RE.match(line)
        if not m:
            continue
        num, name, nums = m.groups()
        name = name.strip()
        if num.upper() == "#" or name.upper().startswith("PLAYER"):
            continue
        if not re.search(r"[A-Za-z]", name):
            continue
        is_team = (num.upper() == "TM")
        # The 'TM Team' row holds bench/team-charged figures (draw controls,
        # turnovers, fouls not attributed to an individual). It must be parsed
        # or the column sums will not reconcile with the Totals row, but it is
        # not a person, so it is flagged and excluded from every leaderboard.
        if name.lower() in NON_PLAYER_ROWS and not is_team:
            continue
        rec = {"number": num, "name": re.sub(r"\s+,", ",", name)}
        rec.update(zip(PLAYER_FIELDS, [int(v) for v in nums.split()]))
        rec["is_team_row"] = is_team
        players.append(rec)
    return players, totals, opps


def parse_goalies(right: list[str]) -> list[dict]:
    out = []
    for line in right:
        agg = GOALIE_AGG_RE.match(line)
        if agg:
            label, gp, mins, ga, gaa, saves, pct, rec = agg.groups()
            mm, ss = mins.split(":")
            out.append({
                "number": "", "name": label, "gp": int(gp),
                "minutes_str": mins, "minutes": int(mm) + int(ss) / 60.0,
                "goals_allowed": int(ga), "gaa": float(gaa),
                "saves": int(saves), "save_pct": float(pct),
                "record": rec, "is_aggregate": True,
                "is_stated_total": label.lower() == "totals",
            })
            continue
        m = GOALIE_RE.match(line)
        if not m:
            continue
        num, name, gp, mins, ga, gaa, saves, pct, rec = m.groups()
        mm, ss = mins.split(":")
        out.append({
            "number": num,
            "name": re.sub(r"\s+,", ",", name.strip()),
            "gp": int(gp),
            "minutes_str": mins,
            "minutes": int(mm) + int(ss) / 60.0,
            "goals_allowed": int(ga),
            "gaa": float(gaa),
            "saves": int(saves),
            "save_pct": float(pct) if pct.startswith(".") else float(pct),
            "record": rec,
            "is_aggregate": name.strip().lower() in NON_PLAYER_ROWS,
            "is_stated_total": False,
        })
    return out


def parse_period_tables(right: list[str]) -> dict[str, dict[str, list[int]]]:
    """
    Return {table_name: {'Syracuse': [...9 values...], 'Opponents': [...]}}.

    Each table is 1st, 2nd, 3rd, 4th, then four overtime columns, then Total.
    Rows are attached to whichever header most recently preceded them.
    """
    tables: dict[str, dict[str, list[int]]] = {}
    current = None
    for line in right:
        h = PERIOD_HEADER_RE.match(line)
        if h:
            current = h.group(1).strip()
            tables.setdefault(current, {})
            continue
        m = PERIOD_ROW_RE.match(line)
        if m and current:
            who, nums = m.groups()
            tables[current][who] = [int(v) for v in nums.split()]
    return tables


def parse_team_stats(left: list[str]) -> dict[str, tuple[str, str]]:
    """
    Return {label: (syracuse_value, opponent_value)} for the team statistics
    block, values kept as strings since the block mixes '193-517', '.373'
    and '9.65'.
    """
    stats: dict[str, tuple[str, str]] = {}
    pat = re.compile(r"^(.+?)\s+([\d.,:-]+(?:-[\d.,]+)?)\s+([\d.,:-]+(?:-[\d.,]+)?)\s*$")
    for line in left:
        if GAME_RE.match(line):
            continue
        m = pat.match(line)
        if not m:
            continue
        label, a, b = (g.strip() for g in m.groups())
        if not re.search(r"[A-Za-z]", label):
            continue
        stats[label] = (a, b)
    return stats


PERIOD_LABELS = ["1st", "2nd", "3rd", "4th", "OT1", "OT2", "OT3", "OT4", "Total"]


# ===========================================================================
# INTEGRITY CHECKS
# ===========================================================================
def check_integrity(games, players, totals, opps, tables) -> list[tuple[str, bool, str]]:
    """
    Cross-check the parse against figures the PDF states independently.

    These validate extraction, not any answer. A failure here means a number
    below is untrustworthy, so run this before reading anything else.
    """
    checks = []

    def add(name, ok, detail):
        checks.append((name, bool(ok), detail))

    real = [p for p in players if not p["is_team_row"]]

    if totals:
        sf = sum(g["goals_for"] for g in games)
        add("schedule goals_for == Totals G",
            sf == totals.get("g"), f"schedule={sf} totals={totals.get('g')}")
        pg = sum(p["g"] for p in players)
        add("sum(player G) == Totals G",
            pg == totals.get("g"), f"players={pg} totals={totals.get('g')}")
        for f in ["a", "pts", "sh", "gb", "dc", "to", "ct"]:
            s = sum(p[f] for p in players)
            add(f"sum(player {f.upper()}) == Totals {f.upper()}",
                s == totals.get(f), f"players={s} totals={totals.get(f)}")
        add("Totals GP == distinct scheduled games",
            totals.get("gp") == len(games),
            f"totals_gp={totals.get('gp')} scheduled={len(games)}")

    if opps:
        sa = sum(g["goals_against"] for g in games)
        add("schedule goals_against == Opponents G",
            sa == opps.get("g"), f"schedule={sa} opponents={opps.get('g')}")

    for tname, tab in tables.items():
        for who, vals in tab.items():
            if len(vals) == len(PERIOD_LABELS):
                body, tot = sum(vals[:-1]), vals[-1]
                add(f"{tname} / {who}: periods sum to stated Total",
                    body == tot, f"sum(periods)={body} stated={tot}")

    gt = tables.get("Goals by Period", {})
    if gt.get("Syracuse") and totals:
        add("Goals by Period total == Totals G",
            gt["Syracuse"][-1] == totals.get("g"),
            f"periods={gt['Syracuse'][-1]} totals={totals.get('g')}")

    wl = [g["result"] for g in games]
    add("every game has a W or L", all(r in "WL" for r in wl), f"n={len(wl)}")
    add("no duplicate game dates",
        len({g["date"] for g in games}) == len(games),
        f"unique={len({g['date'] for g in games})} rows={len(games)}")
    add("player rows parsed", len(real) > 0, f"n_players={len(real)}")
    return checks


# ===========================================================================
# SMALL DESCRIPTIVE HELPERS
# ===========================================================================
def describe(values: list[float], label: str, places: int = 2) -> dict:
    """Standard descriptive summary for a numeric vector."""
    v = [float(x) for x in values]
    n = len(v)
    if n == 0:
        return {"label": label, "n": 0}
    s = sorted(v)
    d = {
        "label": label, "n": n,
        "mean": st.mean(v), "median": st.median(v),
        "min": s[0], "max": s[-1], "range": s[-1] - s[0],
        "sum": sum(v),
        "stdev": st.stdev(v) if n > 1 else None,
        "variance": st.pvariance(v) if n > 1 else None,
        "q1": pctl(s, 0.25), "q3": pctl(s, 0.75),
        "iqr": pctl(s, 0.75) - pctl(s, 0.25),
        "mode_values": modes(v),
    }
    d["cv"] = (d["stdev"] / d["mean"]) if d["stdev"] and d["mean"] else None
    d["mean_over_median"] = (d["mean"] / d["median"]) if d["median"] else None
    d["skew_pearson2"] = (3 * (d["mean"] - d["median"]) / d["stdev"]) \
        if d["stdev"] else None
    return d


def pctl(ordered: list[float], q: float) -> float:
    """Linear-interpolation percentile on a sorted list."""
    n = len(ordered)
    if n == 1:
        return ordered[0]
    pos = (n - 1) * q
    lo, hi = int(pos), min(int(pos) + 1, n - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def correl(a: list[float], b: list[float]):
    """Pearson r, or None when either series has no variance."""
    if len(a) != len(b) or len(a) < 2:
        return None
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = sum((x - ma) ** 2 for x in a) ** 0.5
    db = sum((y - mb) ** 2 for y in b) ** 0.5
    return (num / (da * db)) if da and db else None


def modes(v: list[float]) -> list[float]:
    c = defaultdict(int)
    for x in v:
        c[x] += 1
    top = max(c.values())
    return sorted(k for k, n in c.items() if n == top) if top > 1 else []


def print_describe(d: dict, indent: str = "    ") -> None:
    if d.get("n", 0) == 0:
        print(f"{indent}{d['label']}: no observations")
        return
    f = lambda x, p=3: "n/a" if x is None else f"{x:,.{p}f}"
    print(f"{indent}{d['label']}  (n={d['n']})")
    print(f"{indent}  mean {f(d['mean'])} | median {f(d['median'])} | "
          f"stdev {f(d['stdev'])} | var {f(d['variance'])}")
    print(f"{indent}  min {f(d['min'],2)} | Q1 {f(d['q1'],2)} | "
          f"Q3 {f(d['q3'],2)} | max {f(d['max'],2)} | IQR {f(d['iqr'],2)}")
    print(f"{indent}  sum {f(d['sum'],2)} | CV {f(d['cv'])} | "
          f"mean/median {f(d['mean_over_median'])} | "
          f"skew(Pearson2) {f(d['skew_pearson2'])}")
    if d["mode_values"]:
        print(f"{indent}  mode(s) {d['mode_values']}")


def freq_table(values, indent: str = "    ", label: str = "value") -> None:
    c = defaultdict(int)
    for v in values:
        c[v] += 1
    n = sum(c.values())
    print(f"{indent}{label:>14} {'count':>7} {'pct':>8} {'cum pct':>9}")
    cum = 0
    for k in sorted(c):
        cum += c[k]
        print(f"{indent}{str(k):>14} {c[k]:>7} {100*c[k]/n:>7.2f}% "
              f"{100*cum/n:>8.2f}%")


def header(n: int, question: str) -> None:
    print()
    print("=" * 78)
    print(f"Q{n}. {question}")
    print("=" * 78)


# ===========================================================================
# Q1
# ===========================================================================
def q1_games_played(games, players, totals, goalies) -> dict:
    header(1, "How many games did this team play this season?")

    scheduled = len(games)
    wins = sum(1 for g in games if g["result"] == "W")
    losses = sum(1 for g in games if g["result"] == "L")
    max_gp = max((p["gp"] for p in players), default=None)
    totals_gp = totals.get("gp")
    listed = [gk for gk in goalies if not gk.get("is_stated_total")
              and gk["name"].lower() != "opponents"]
    goalie_gp_sum = sum(gk["gp"] for gk in listed)
    goalie_stated = next((gk["gp"] for gk in goalies
                          if gk.get("is_stated_total")), None)

    print("\n  Independent counts in the document")
    print(f"    schedule rows parsed                : {scheduled}")
    print(f"    wins + losses from result column    : {wins} + {losses} = {wins+losses}")
    print(f"    'Totals' row GP                     : {totals_gp}")
    print(f"    max GP across individual players    : {max_gp}")

    agree = {scheduled, wins + losses, totals_gp, max_gp} - {None}
    print(f"\n    distinct values among those counts  : {sorted(agree)}")
    print(f"    all agree                           : {len(agree) == 1}")

    print("\n  Goalie table GP (counts appearances, not games)")
    for gk in goalies:
        if gk["name"].lower() == "opponents":
            continue
        tag = "  <- stated total" if gk.get("is_stated_total") else ""
        print(f"    {gk['name']:<24} GP={gk['gp']:<4} MIN={gk['minutes_str']}{tag}")
    print(f"    sum of the listed rows              : {goalie_gp_sum} "
          f"({' + '.join(str(gk['gp']) for gk in listed)})")
    print(f"    stated Totals GP                    : {goalie_stated}")
    if goalie_stated is not None:
        print(f"    listed sum matches stated Totals    : "
              f"{goalie_gp_sum == goalie_stated}")
        print(f"    exceeds scheduled games by          : "
              f"{goalie_stated - scheduled} (a game with two goalies is "
              f"counted twice)")

    print("\n  Games by site")
    freq_table([g["site"] for g in games], label="site")
    print("\n  Games by result")
    freq_table([g["result"] for g in games], label="result")

    return {
        "scheduled_games": scheduled, "wins": wins, "losses": losses,
        "record": f"{wins}-{losses}", "totals_row_gp": totals_gp,
        "max_player_gp": max_gp, "counts_agree": len(agree) == 1,
        "goalie_gp_sum": goalie_gp_sum, "goalie_stated_total_gp": goalie_stated,
        "first_game": games[0] if games else None,
        "last_game": games[-1] if games else None,
    }


# ===========================================================================
# Q2
# ===========================================================================
def q2_top_scorer(players, totals, top_n: int = 10) -> dict:
    header(2, "Which player scored the most goals?")

    real = [p for p in players if not p["is_team_row"]]
    goals = [p["g"] for p in real]
    team_g = totals.get("g") or sum(goals)
    team_sh = totals.get("sh") or sum(p["sh"] for p in real)

    ranked = sorted(real, key=lambda p: (-p["g"], p["name"]))
    lead = ranked[0]
    ties = [p["name"] for p in ranked if p["g"] == lead["g"]]

    print("\n  Goal distribution across all rostered players")
    print_describe(describe(goals, "goals per player"))
    nonzero = [g for g in goals if g > 0]
    print(f"\n    players with >= 1 goal              : {len(nonzero)} of {len(real)}")
    print_describe(describe(nonzero, "goals among scorers only"))

    print(f"\n  Top {top_n} by goals")
    print(f"    {'#':>4} {'player':<24} {'G':>4} {'SH':>5} {'sh%':>7} "
          f"{'GP':>4} {'G/GP':>6} {'%team G':>8} {'z':>7}")
    m, sd = st.mean(goals), (st.stdev(goals) if len(goals) > 1 else 0)
    for p in ranked[:top_n]:
        shp = p["g"] / p["sh"] if p["sh"] else 0.0
        z = (p["g"] - m) / sd if sd else 0.0
        print(f"    {p['number']:>4} {p['name']:<24} {p['g']:>4} {p['sh']:>5} "
              f"{shp:>7.3f} {p['gp']:>4} "
              f"{p['g']/p['gp'] if p['gp'] else 0:>6.2f} "
              f"{100*p['g']/team_g if team_g else 0:>7.2f}% {z:>7.2f}")

    gap = lead["g"] - (ranked[1]["g"] if len(ranked) > 1 else 0)
    print(f"\n    leader                              : {lead['name']} "
          f"(#{lead['number']}) with {lead['g']} goals")
    print(f"    tied at the top                     : "
          f"{ties if len(ties) > 1 else 'no tie'}")
    print(f"    gap to second                       : {gap}")
    print(f"    leader share of team goals          : "
          f"{100*lead['g']/team_g if team_g else 0:.2f}% "
          f"({lead['g']} of {team_g})")
    print(f"    leader share of team shots          : "
          f"{100*lead['sh']/team_sh if team_sh else 0:.2f}% "
          f"({lead['sh']} of {team_sh})")
    print(f"    leader z-score in goals             : "
          f"{(lead['g']-m)/sd if sd else 0:.2f}")

    print("\n  Leader's other category ranks (1 = highest on team)")
    for f in ["pts", "a", "sh", "dc", "gb", "ct", "to", "gw"]:
        order = sorted(real, key=lambda p: -p[f])
        rank = next(i for i, p in enumerate(order, 1) if p["name"] == lead["name"])
        print(f"    {f.upper():<6} value {lead[f]:>5}   rank {rank} of {len(real)}")

    return {
        "leader": {k: lead[k] for k in ["number", "name"] + PLAYER_FIELDS},
        "tied_leaders": ties,
        "gap_to_second": gap,
        "runners_up": [{"name": p["name"], "g": p["g"]} for p in ranked[1:4]],
        "team_goals": team_g,
        "leader_pct_team_goals": 100 * lead["g"] / team_g if team_g else None,
        "leader_pct_team_shots": 100 * lead["sh"] / team_sh if team_sh else None,
        "goal_distribution": describe(goals, "goals per player"),
    }


# ===========================================================================
# Q3
# ===========================================================================
def q3_margin_of_victory(games) -> dict:
    header(3, "What was the team's average margin of victory in wins?")

    wins = [g for g in games if g["result"] == "W"]
    losses = [g for g in games if g["result"] == "L"]
    wm = [g["margin"] for g in wins]
    lm = [abs(g["margin"]) for g in losses]

    print("\n  Margin of victory in wins")
    print_describe(describe(wm, "winning margin (goals)"))
    print(f"\n    total goal differential across wins : {sum(wm)}")
    print(f"    arithmetic mean                     : "
          f"{sum(wm)}/{len(wm)} = {st.mean(wm):.4f}")

    print("\n  Frequency distribution of winning margins")
    freq_table(wm, label="margin")

    print("\n  Wins grouped by margin")
    by = defaultdict(list)
    for g in wins:
        by[g["margin"]].append(f"{g['opponent_raw']} ({g['goals_for']}-{g['goals_against']})")
    for k in sorted(by):
        print(f"    {k:>2} goal(s), {len(by[k])} game(s): {', '.join(by[k])}")

    one_to_three = sum(1 for x in wm if x <= 3)
    print(f"\n    wins by 3 goals or fewer            : "
          f"{one_to_three} of {len(wm)} ({100*one_to_three/len(wm):.1f}%)")
    print(f"    mean minus median                   : "
          f"{st.mean(wm) - st.median(wm):+.4f}  "
          f"(positive => right tail pulls the mean up)")

    print("\n  Comparison with losses")
    print_describe(describe(lm, "losing margin (goals)"))
    if lm:
        worst = max(losses, key=lambda g: abs(g["margin"]))
        trimmed = [abs(g["margin"]) for g in losses if g is not worst]
        print(f"\n    widest loss                         : "
              f"{worst['opponent_raw']} "
              f"({worst['goals_for']}-{worst['goals_against']}, "
              f"margin {worst['margin']})")
        if trimmed:
            print(f"    mean losing margin excluding it     : "
                  f"{st.mean(trimmed):.4f} (n={len(trimmed)})")

    print("\n  Reconciliation against season totals")
    print(f"    goals scored in wins + losses       : "
          f"{sum(g['goals_for'] for g in wins)} + "
          f"{sum(g['goals_for'] for g in losses)} = "
          f"{sum(g['goals_for'] for g in games)}")
    print(f"    goals allowed in wins + losses      : "
          f"{sum(g['goals_against'] for g in wins)} + "
          f"{sum(g['goals_against'] for g in losses)} = "
          f"{sum(g['goals_against'] for g in games)}")

    print("\n  Margin by site")
    for site in ["home", "away", "neutral"]:
        sub = [g["margin"] for g in wins if g["site"] == site]
        if sub:
            print(f"    {site:<8} n={len(sub):<3} mean {st.mean(sub):>6.2f} "
                  f"median {st.median(sub):>5.1f}")

    return {
        "n_wins": len(wins),
        "mean_margin_of_victory": st.mean(wm) if wm else None,
        "median_margin_of_victory": st.median(wm) if wm else None,
        "total_goal_differential_in_wins": sum(wm),
        "winning_margin_stats": describe(wm, "winning margin"),
        "losing_margin_stats": describe(lm, "losing margin"),
        "wins_by_3_or_fewer": one_to_three,
        "margin_frequency": {str(k): len(v) for k, v in sorted(by.items())},
    }


# ===========================================================================
# Q4
# ===========================================================================
def q4_highest_combined(games, top_n: int = 5) -> dict:
    header(4, "Which game had the highest combined score?")

    comb = [g["combined"] for g in games]
    print("\n  Combined score distribution")
    print_describe(describe(comb, "combined goals per game"))

    ranked = sorted(games, key=lambda g: (-g["combined"], g["date"]))
    hi = ranked[0]
    tied_hi = [g for g in games if g["combined"] == hi["combined"]]
    lo_val = min(comb)
    tied_lo = [g for g in games if g["combined"] == lo_val]

    print(f"\n  Highest {top_n} by combined score")
    print(f"    {'date':<10} {'opponent':<22} {'site':<8} {'R':<2} "
          f"{'score':>7} {'comb':>5} {'margin':>7}")
    for g in ranked[:top_n]:
        print(f"    {g['date']:<10} {g['opponent']:<22} {g['site']:<8} "
              f"{g['result']:<2} "
              f"{str(g['goals_for'])+'-'+str(g['goals_against']):>7} "
              f"{g['combined']:>5} {g['margin']:>+7}")

    print(f"\n  Lowest {top_n} by combined score")
    for g in sorted(games, key=lambda g: (g["combined"], g["date"]))[:top_n]:
        print(f"    {g['date']:<10} {g['opponent']:<22} {g['site']:<8} "
              f"{g['result']:<2} "
              f"{str(g['goals_for'])+'-'+str(g['goals_against']):>7} "
              f"{g['combined']:>5} {g['margin']:>+7}")

    print(f"\n    maximum combined score              : {hi['combined']}")
    print(f"    tied at the maximum                 : "
          f"{[g['opponent_raw'] for g in tied_hi] if len(tied_hi) > 1 else 'no tie'}")
    print(f"    minimum combined score              : {lo_val}")
    print(f"    tied at the minimum                 : "
          f"{[g['opponent_raw'] for g in tied_lo] if len(tied_lo) > 1 else 'no tie'}")
    z = ((hi["combined"] - st.mean(comb)) / st.stdev(comb)) if len(comb) > 1 else None
    print(f"    z-score of the maximum              : "
          f"{'n/a' if z is None else f'{z:.2f}'}")
    print(f"    is the max also the widest margin   : "
          f"{abs(hi['margin']) == max(abs(g['margin']) for g in games)}")
    print(f"    max goals allowed in any game       : "
          f"{max(g['goals_against'] for g in games)}")

    print("\n  Frequency distribution of combined scores")
    freq_table(comb, label="combined")

    print("\n  Repeat opponents (same opponent name more than once)")
    seen = defaultdict(list)
    for g in games:
        seen[g["opponent"].lower()].append(g)
    for k, v in seen.items():
        if len(v) > 1:
            print(f"    {v[0]['opponent']}: " + "; ".join(
                f"{g['date']} {g['goals_for']}-{g['goals_against']} "
                f"({g['result']}, comb {g['combined']})" for g in v))

    print("\n  Reconciliation")
    print(f"    sum of all combined scores          : {sum(comb)}")
    print(f"    goals for + goals against           : "
          f"{sum(g['goals_for'] for g in games)} + "
          f"{sum(g['goals_against'] for g in games)} = "
          f"{sum(g['goals_for'] for g in games)+sum(g['goals_against'] for g in games)}")

    return {
        "max_combined": hi["combined"],
        "max_game": {k: hi[k] for k in
                     ["date", "opponent", "site", "result",
                      "goals_for", "goals_against", "combined", "margin"]},
        "tied_at_max": [g["opponent_raw"] for g in tied_hi],
        "min_combined": lo_val,
        "tied_at_min": [g["opponent_raw"] for g in tied_lo],
        "next_highest": [{"opponent": g["opponent"], "combined": g["combined"],
                          "score": f"{g['goals_for']}-{g['goals_against']}"}
                         for g in ranked[1:4]],
        "combined_stats": describe(comb, "combined goals"),
    }


# ===========================================================================
# Q5
# ===========================================================================
def q5_top_performer(players, totals, goalies, games, team_stats) -> dict:
    """
    'Top performer' has no single definition in a box score, so this reports
    several defensible rankings instead of asserting one: raw category leaders,
    share of team total per category, a z-score composite over offensive and
    defensive categories, and the goalie comparison against opponents.
    """
    header(5, "Who would you classify as the top performer this season?")

    real = [p for p in players if not p["is_team_row"]]
    cats = ["g", "a", "pts", "sh", "gw", "gb", "dc", "to", "ct", "fouls"]

    print("\n  Category leaders (raw)")
    leaders = {}
    for f in cats:
        top = max(real, key=lambda p: p[f])
        tied = [p["name"] for p in real if p[f] == top[f]]
        team_v = totals.get(f)
        share = 100 * top[f] / team_v if team_v else None
        leaders[f] = {"name": top["name"], "value": top[f],
                      "team_total": team_v, "pct_of_team": share,
                      "tied": tied if len(tied) > 1 else []}
        print(f"    {f.upper():<6} {top['name']:<24} {top[f]:>5}  "
              f"team {str(team_v):>5}  "
              f"{'' if share is None else f'{share:5.1f}% of team'}"
              f"{'   TIED' if len(tied) > 1 else ''}")

    print("\n  Concentration: how dominant is each category leader")
    print(f"    {'cat':<6} {'leader':<24} {'value':>6} {'2nd':>6} "
          f"{'lead/2nd':>9} {'%team':>7} {'z':>6}")
    for f in cats:
        order = sorted(real, key=lambda p: -p[f])
        v1 = order[0][f]
        v2 = order[1][f] if len(order) > 1 else 0
        col = [p[f] for p in real]
        sd = st.stdev(col) if len(col) > 1 else 0
        z = (v1 - st.mean(col)) / sd if sd else 0
        team_v = totals.get(f)
        print(f"    {f.upper():<6} {order[0]['name']:<24} {v1:>6} {v2:>6} "
              f"{(v1/v2 if v2 else float('inf')):>9.2f} "
              f"{(100*v1/team_v if team_v else 0):>6.1f}% {z:>6.2f}")

    OFF = ["g", "a", "pts", "gw"]
    DEF = ["gb", "dc", "ct"]
    NEG = ["to", "fouls"]
    print(f"\n  Z-score composite  (offense {OFF} + defense {DEF} "
          f"minus {NEG})")
    print("    Unweighted sum of per-category z-scores. Volume-sensitive and "
          "position-blind; shown as one lens, not a verdict.")
    zs = {}
    for f in cats:
        col = [p[f] for p in real]
        m = st.mean(col)
        sd = st.stdev(col) if len(col) > 1 else 0
        for p in real:
            zs.setdefault(p["name"], {})[f] = ((p[f] - m) / sd) if sd else 0.0

    comp = []
    for p in real:
        z = zs[p["name"]]
        off = sum(z[f] for f in OFF)
        dfn = sum(z[f] for f in DEF)
        neg = sum(z[f] for f in NEG)
        comp.append({"name": p["name"], "number": p["number"], "gp": p["gp"],
                     "z_off": off, "z_def": dfn, "z_neg": neg,
                     "composite": off + dfn - neg,
                     "composite_no_penalty": off + dfn})
    comp.sort(key=lambda r: -r["composite"])
    print(f"\n    {'player':<24} {'GP':>4} {'z_off':>7} {'z_def':>7} "
          f"{'z_neg':>7} {'composite':>10} {'no_penalty':>11}")
    for r in comp[:8]:
        print(f"    {r['name']:<24} {r['gp']:>4} {r['z_off']:>7.2f} "
              f"{r['z_def']:>7.2f} {r['z_neg']:>7.2f} "
              f"{r['composite']:>10.2f} {r['composite_no_penalty']:>11.2f}")

    print("\n  Efficiency for the high-volume shooters (SH >= 20)")
    team_g, team_sh = totals.get("g"), totals.get("sh")
    team_pct = team_g / team_sh if team_g and team_sh else None
    print(f"    team shooting pct                   : "
          f"{'n/a' if team_pct is None else f'{team_pct:.4f}'}")
    print(f"    {'player':<24} {'G':>4} {'SH':>5} {'sh%':>7} "
          f"{'vs team':>8} {'TO':>4} {'G/TO':>6} {'GW':>4}")
    for p in sorted([p for p in real if p["sh"] >= 20], key=lambda p: -p["g"]):
        pct = p["g"] / p["sh"]
        print(f"    {p['name']:<24} {p['g']:>4} {p['sh']:>5} {pct:>7.3f} "
              f"{(pct-team_pct if team_pct else 0):>+8.3f} {p['to']:>4} "
              f"{(p['g']/p['to'] if p['to'] else float('inf')):>6.2f} "
              f"{p['gw']:>4}")

    n_wins = sum(1 for g in games if g["result"] == "W")
    print(f"\n  Game-winning goals (team wins = {n_wins})")
    for p in sorted([p for p in real if p["gw"] > 0], key=lambda p: -p["gw"]):
        print(f"    {p['name']:<24} GW={p['gw']:<3} "
              f"{100*p['gw']/n_wins if n_wins else 0:5.1f}% of team wins")

    print("\n  Draw control concentration (possession source)")
    dc_team = totals.get("dc")
    dc_line = next((v for k, v in team_stats.items()
                    if k.strip().upper().startswith("DRAW CONTROL")), None)
    if dc_line:
        print(f"    team vs opponents (from team stats) : "
              f"{dc_line[0]} to {dc_line[1]}")
    for p in sorted(real, key=lambda p: -p["dc"])[:5]:
        print(f"    {p['name']:<24} DC={p['dc']:<4} "
              f"{100*p['dc']/dc_team if dc_team else 0:5.1f}% of team")

    print("\n  Caused-turnover concentration (defensive source)")
    ct_team = totals.get("ct")
    for p in sorted(real, key=lambda p: -p["ct"])[:5]:
        print(f"    {p['name']:<24} CT={p['ct']:<4} "
              f"{100*p['ct']/ct_team if ct_team else 0:5.1f}% of team")

    print("\n  Goalies vs the goalies they faced")
    for gk in goalies:
        tag = "  (aggregate row)" if gk["is_aggregate"] else ""
        print(f"    {gk['name']:<24} MIN {gk['minutes_str']:>9} "
              f"GA {gk['goals_allowed']:>4} SV {gk['saves']:>4} "
              f"SV% {gk['save_pct']:.3f} GAA {gk['gaa']:>6.2f} "
              f"{gk['record']}{tag}")

    print("\n  Metrics the document does not contain")
    for m in ["possessions", "time on field / minutes for field players",
              "defensive assignment or matchup data", "shot location or quality",
              "on/off or plus-minus"]:
        print(f"    - {m}")

    return {
        "category_leaders": leaders,
        "z_composite_ranking": comp[:8],
        "n_team_wins": n_wins,
        "gw_leaders": sorted(
            [{"name": p["name"], "gw": p["gw"],
              "pct_of_wins": 100 * p["gw"] / n_wins if n_wins else None}
             for p in real if p["gw"] > 0], key=lambda r: -r["gw"]),
        "goalies": [{k: gk[k] for k in
                     ["name", "gp", "minutes_str", "goals_allowed", "saves",
                      "save_pct", "gaa", "record", "is_aggregate"]}
                    for gk in goalies],
    }


# ===========================================================================
# Q6
# ===========================================================================
def q6_quarter_dominance(tables) -> dict:
    header(6, "What was the team's most and least dominated quarter?")

    goals = tables.get("Goals by Period", {})
    shots = tables.get("Shots by Period", {})
    sog = tables.get("Shot on Goal", {})
    saves = tables.get("Saves by Period", {})

    if not goals.get("Syracuse") or not goals.get("Opponents"):
        print("\n  Goals by Period table not parsed; cannot answer.")
        return {"error": "Goals by Period not parsed"}

    idx = {lab: i for i, lab in enumerate(PERIOD_LABELS)}
    quarters = ["1st", "2nd", "3rd", "4th"]

    def val(tab, who, q):
        v = tab.get(who)
        return v[idx[q]] if v and idx[q] < len(v) else None

    print("\n  Regulation quarters")
    print(f"    {'Q':<5} {'SYR G':>6} {'OPP G':>6} {'diff':>6} "
          f"{'SYR sh':>7} {'OPP sh':>7} {'SYR sh%':>8} {'OPP sh%':>8} "
          f"{'SYR SOG':>8} {'OPP SOG':>8}")
    rows = []
    for q in quarters:
        sg, og = val(goals, "Syracuse", q), val(goals, "Opponents", q)
        ss, os_ = val(shots, "Syracuse", q), val(shots, "Opponents", q)
        sq, oq = val(sog, "Syracuse", q), val(sog, "Opponents", q)
        spct = sg / ss if sg is not None and ss else None
        opct = og / os_ if og is not None and os_ else None
        rows.append({"quarter": q, "syr_goals": sg, "opp_goals": og,
                     "goal_diff": (sg - og) if None not in (sg, og) else None,
                     "syr_shots": ss, "opp_shots": os_,
                     "syr_shot_pct": spct, "opp_shot_pct": opct,
                     "syr_sog": sq, "opp_sog": oq,
                     "shot_diff": (ss - os_) if None not in (ss, os_) else None})
        f = lambda x, p=3: "n/a" if x is None else (f"{x:.{p}f}" if isinstance(x, float) else str(x))
        print(f"    {q:<5} {f(sg,0):>6} {f(og,0):>6} "
              f"{('%+d' % (sg-og)) if None not in (sg,og) else 'n/a':>6} "
              f"{f(ss,0):>7} {f(os_,0):>7} {f(spct):>8} {f(opct):>8} "
              f"{f(sq,0):>8} {f(oq,0):>8}")

    valid = [r for r in rows if r["goal_diff"] is not None]
    best = max(valid, key=lambda r: r["goal_diff"])
    worst = min(valid, key=lambda r: r["goal_diff"])
    diffs = [r["goal_diff"] for r in valid]

    print("\n  Goal-differential distribution across the four quarters")
    print_describe(describe(diffs, "quarter goal differential"))

    print(f"\n    most dominated quarter              : "
          f"{best['quarter']} ({best['goal_diff']:+d}: "
          f"{best['syr_goals']} to {best['opp_goals']})")
    print(f"    least dominated quarter             : "
          f"{worst['quarter']} ({worst['goal_diff']:+d}: "
          f"{worst['syr_goals']} to {worst['opp_goals']})")
    print(f"    spread between them                 : "
          f"{best['goal_diff'] - worst['goal_diff']} goals")
    pos = [r["quarter"] for r in valid if r["goal_diff"] > 0]
    neg = [r["quarter"] for r in valid if r["goal_diff"] < 0]
    print(f"    quarters won / lost                 : {pos} / {neg}")
    print(f"    differential excluding {worst['quarter']:<12} : "
          f"{sum(r['goal_diff'] for r in valid if r is not worst):+d}")

    print(f"\n  Is {worst['quarter']} adverse on every dimension")
    checks = {
        "outscored": worst["goal_diff"] < 0,
        "outshot": (worst["shot_diff"] is not None and worst["shot_diff"] < 0),
        "worst SYR shooting pct of the four": (
            worst["syr_shot_pct"] is not None and
            worst["syr_shot_pct"] == min(r["syr_shot_pct"] for r in valid
                                        if r["syr_shot_pct"] is not None)),
        "best OPP shooting pct of the four": (
            worst["opp_shot_pct"] is not None and
            worst["opp_shot_pct"] == max(r["opp_shot_pct"] for r in valid
                                        if r["opp_shot_pct"] is not None)),
    }
    for k, v in checks.items():
        print(f"    {k:<38}: {v}")

    if saves.get("Syracuse"):
        print("\n  Goalkeeping by quarter")
        print(f"    {'Q':<5} {'saves':>6} {'GA':>5} {'save%':>8}")
        for r in rows:
            q = r["quarter"]
            sv = val(saves, "Syracuse", q)
            ga = r["opp_goals"]
            pct = sv / (sv + ga) if sv is not None and ga is not None and (sv + ga) else None
            print(f"    {q:<5} {str(sv):>6} {str(ga):>5} "
                  f"{'n/a' if pct is None else f'{pct:.3f}':>8}")

    print("\n  Overtime columns")
    for tname in ["Goals by Period", "Shots by Period", "Saves by Period", "Shot on Goal"]:
        tab = tables.get(tname, {})
        for who in ["Syracuse", "Opponents"]:
            v = tab.get(who)
            if v and len(v) == len(PERIOD_LABELS):
                ot = v[idx["OT1"]:idx["OT4"] + 1]
                if any(ot):
                    print(f"    {tname:<18} {who:<10} OT1-OT4 {ot}")

    print("\n  Internal consistency of the by-period tables")
    for tname, tab in tables.items():
        for who, v in tab.items():
            if len(v) == len(PERIOD_LABELS):
                s = sum(v[:-1])
                flag = "OK" if s == v[-1] else f"MISMATCH (diff {v[-1]-s:+d})"
                print(f"    {tname:<18} {who:<10} "
                      f"sum(periods)={s:<6} stated={v[-1]:<6} {flag}")

    return {
        "quarters": rows,
        "most_dominated": {"quarter": best["quarter"], "diff": best["goal_diff"],
                           "syr": best["syr_goals"], "opp": best["opp_goals"]},
        "least_dominated": {"quarter": worst["quarter"], "diff": worst["goal_diff"],
                            "syr": worst["syr_goals"], "opp": worst["opp_goals"]},
        "diff_distribution": describe(diffs, "quarter goal differential"),
        "adverse_on_all_dimensions": checks,
    }


# ===========================================================================
# Q7
# ===========================================================================
def q7_fair_play(players, totals, opps, team_stats, min_gp_grid=(1, 10, 15, 18)) -> dict:
    """
    Fair play is a conduct award and a box score cannot measure conduct, so
    this reports the discipline evidence that does exist and flags what is
    absent rather than producing a single winner.

    Three problems with sorting ascending on the FOULS column, each addressed
    below: it rewards low playing time, it penalises defenders for doing their
    job, and it treats one whistle over twenty games as a meaningful gap.
    """
    header(7, "Who would you give the fair play award to? "
              "How would you judge this metric?")

    real = [p for p in players if not p["is_team_row"]]
    team_row = next((p for p in players if p["is_team_row"]), None)

    print("\n  Discipline columns available in this document")
    print(f"    per-player fields parsed          : {', '.join(f.upper() for f in PLAYER_FIELDS)}")
    for term in ["card", "yellow", "red", "green", "ejection", "suspension",
                 "misconduct", "penalt"]:
        # Word-boundary match: a plain substring test reports "Goals Scored Avg"
        # as a hit for "red", because "Scored" contains it.
        pat = re.compile(rf"\b{term}", re.I)
        found = [k for k in team_stats if pat.search(k)] + \
                [f for f in PLAYER_FIELDS if pat.search(f)]
        print(f"    columns matching {term!r:<12}      : "
              f"{found if found else 'NONE PRESENT'}")

    print("\n  Team-level discipline context")
    tf, of_ = totals.get("fouls"), opps.get("fouls")
    print(f"    team fouls                        : {tf}")
    print(f"    opponent fouls                    : {of_}")
    if tf and of_:
        print(f"    differential                      : {tf - of_:+d} "
              f"({'more' if tf > of_ else 'fewer'} fouls than opponents)")
    if team_row:
        print(f"    fouls on the TM 'Team' row        : {team_row['fouls']} "
              f"(not attributable to an individual)")
    ind = sum(p["fouls"] for p in real)
    print(f"    sum of individual player fouls    : {ind}")

    fouls = [p["fouls"] for p in real]
    print("\n  Foul distribution across all rostered players")
    print_describe(describe(fouls, "fouls per player (season total)"))
    print("\n  Frequency of season foul totals")
    freq_table(fouls, label="fouls")

    print("\n  Why ascending-by-fouls is not a usable ranking")
    print("    Foul leaders and their defensive production:")
    print(f"      {'player':<24} {'GP':>4} {'FOULS':>6} {'CT':>5} {'GB':>5} "
          f"{'CT/foul':>8}")
    for p in sorted(real, key=lambda p: -p["fouls"])[:5]:
        r = p["ct"] / p["fouls"] if p["fouls"] else float("inf")
        print(f"      {p['name']:<24} {p['gp']:>4} {p['fouls']:>6} "
              f"{p['ct']:>5} {p['gb']:>5} {r:>8.2f}")
    cf = correl([p["fouls"] for p in real], [p["ct"] for p in real])
    cg = correl([p["fouls"] for p in real], [p["gp"] for p in real])
    cp = correl([p["fouls"] for p in real], [p["pts"] for p in real])
    print(f"\n    r(fouls, caused turnovers)        : "
          f"{'n/a' if cf is None else f'{cf:+.3f}'}")
    print(f"    r(fouls, games played)            : "
          f"{'n/a' if cg is None else f'{cg:+.3f}'}")
    print(f"    r(fouls, points)                  : "
          f"{'n/a' if cp is None else f'{cp:+.3f}'}")
    print("    A positive r with caused turnovers means fouls partly measure")
    print("    defensive engagement; a positive r with GP means they partly")
    print("    measure exposure. Neither is sportsmanship.")

    print("\n  Zero-foul players, with involvement measures")
    zero = sorted([p for p in real if p["fouls"] == 0], key=lambda p: -p["gp"])
    print(f"    {'player':<24} {'GP':>4} {'PTS':>5} {'G':>4} {'A':>4} "
          f"{'SH':>5} {'DC':>4} {'GB':>4} {'CT':>4}")
    for p in zero:
        print(f"    {p['name']:<24} {p['gp']:>4} {p['pts']:>5} {p['g']:>4} "
              f"{p['a']:>4} {p['sh']:>5} {p['dc']:>4} {p['gb']:>4} {p['ct']:>4}")
    print(f"    count of zero-foul players        : {len(zero)} of {len(real)}")

    print("\n  Effect of a minimum-appearance floor")
    floors = {}
    for g in min_gp_grid:
        elig = [p for p in real if p["gp"] >= g]
        z = [p for p in elig if p["fouls"] == 0]
        best = sorted(elig, key=lambda p: (p["fouls"] / p["gp"] if p["gp"] else 9e9,
                                           -p["pts"]))
        floors[g] = {
            "eligible": len(elig),
            "zero_foul": [p["name"] for p in z],
            "lowest_rate": [{"name": p["name"], "gp": p["gp"],
                             "fouls": p["fouls"],
                             "fouls_per_game": p["fouls"] / p["gp"] if p["gp"] else None,
                             "pts": p["pts"]} for p in best[:5]],
        }
        print(f"    GP >= {g:<3} eligible={len(elig):<3} "
              f"zero-foul={len(z)}: {', '.join(p['name'] for p in z) or 'none'}")

    print("\n  Fouls per game among players with GP >= 10, ascending")
    print(f"    {'player':<24} {'GP':>4} {'FOULS':>6} {'F/GP':>7} "
          f"{'PTS':>5} {'CT':>4} {'GB':>4}")
    for p in sorted([p for p in real if p["gp"] >= 10],
                    key=lambda p: (p["fouls"] / p["gp"], -p["pts"])):
        print(f"    {p['name']:<24} {p['gp']:>4} {p['fouls']:>6} "
              f"{p['fouls']/p['gp']:>7.3f} {p['pts']:>5} {p['ct']:>4} {p['gb']:>4}")

    print("\n  Role-adjusted: disruption per foul (defensive volume only)")
    print("    Restricted to CT >= 5 so the ratio is not driven by tiny counts.")
    print(f"    {'player':<24} {'CT':>4} {'GB':>4} {'FOULS':>6} "
          f"{'CT/foul':>8} {'(CT+GB)/foul':>13}")
    dis = []
    for p in sorted([p for p in real if p["ct"] >= 5], key=lambda p: -p["ct"]):
        r1 = p["ct"] / p["fouls"] if p["fouls"] else None
        r2 = (p["ct"] + p["gb"]) / p["fouls"] if p["fouls"] else None
        dis.append({"name": p["name"], "ct": p["ct"], "gb": p["gb"],
                    "fouls": p["fouls"], "ct_per_foul": r1,
                    "ct_gb_per_foul": r2})
        f = lambda x: "inf (0 fouls)" if x is None else f"{x:.2f}"
        print(f"    {p['name']:<24} {p['ct']:>4} {p['gb']:>4} {p['fouls']:>6} "
              f"{f(r1):>8} {f(r2):>13}")

    print("\n  Sensitivity: how large is a one-whistle difference")
    gp_ref = max((p["gp"] for p in real), default=20)
    print(f"    one additional foul over {gp_ref} games   : "
          f"{1/gp_ref:.3f} fouls per game")
    rates = sorted({round(p["fouls"] / p["gp"], 3)
                    for p in real if p["gp"] >= 10})
    print(f"    distinct F/GP values among GP>=10 : {rates[:10]}"
          f"{' ...' if len(rates) > 10 else ''}")
    print("    Gaps of this size are within officiating noise for a 20-game "
          "sample.")

    print("\n  What the document cannot measure")
    for m in ["cards of any colour", "ejections or suspensions",
              "conduct toward officials or opponents",
              "foul severity or type", "penalty minutes",
              "whether a foul was offensive or defensive"]:
        print(f"    - {m}")

    return {
        "team_fouls": tf, "opponent_fouls": of_,
        "team_row_fouls": team_row["fouls"] if team_row else None,
        "individual_foul_sum": ind,
        "foul_distribution": describe(fouls, "fouls per player"),
        "zero_foul_players": [{"name": p["name"], "gp": p["gp"], "pts": p["pts"],
                               "sh": p["sh"], "ct": p["ct"], "gb": p["gb"]}
                              for p in zero],
        "min_gp_floors": floors,
        "fouls_per_game_gp10": sorted(
            [{"name": p["name"], "gp": p["gp"], "fouls": p["fouls"],
              "fouls_per_game": p["fouls"] / p["gp"], "pts": p["pts"]}
             for p in real if p["gp"] >= 10],
            key=lambda r: r["fouls_per_game"]),
        "disruption_per_foul": dis,
        "correlations": {"fouls_vs_ct": cf, "fouls_vs_gp": cg,
                         "fouls_vs_pts": cp},
        "card_data_present": False,
    }


# ===========================================================================
# Q8
# ===========================================================================
def q8_offense_or_defense(games, players, totals, opps, team_stats, tables,
                          target_wins: int = 2) -> dict:
    """
    Diagnose where the target number of additional wins is most available.

    Each loss is classified by whether the defence held the opponent at or
    below its own season average allowed (in which case the loss is attributed
    to scoring) or not. Then the four possession categories are compared, and
    the draw deficit is converted into extra possessions under a stated range
    of goals-per-possession assumptions rather than one invented constant.
    """
    header(8, "As a coach, if I wanted to win two more games this coming "
              "season, should I focus on offense or defense?")

    wins = [g for g in games if g["result"] == "W"]
    losses = [g for g in games if g["result"] == "L"]
    gf_avg = st.mean([g["goals_for"] for g in games])
    ga_avg = st.mean([g["goals_against"] for g in games])

    print("\n  Season baselines")
    print(f"    goals for per game                : {gf_avg:.3f}")
    print(f"    goals against per game            : {ga_avg:.3f}")
    print_describe(describe([g["goals_for"] for g in games], "goals for"))
    print_describe(describe([g["goals_against"] for g in games], "goals against"))

    print("\n  Loss-by-loss diagnosis")
    print("    'defense held' = goals against at or below season average "
          f"allowed ({ga_avg:.2f})")
    print("    'offense short' = goals for at or below season average "
          f"scored ({gf_avg:.2f})")
    print(f"\n    {'date':<10} {'opponent':<20} {'score':>7} {'margin':>7} "
          f"{'def held':>9} {'off short':>10} {'classification':<22}")
    diag = []
    for g in sorted(losses, key=lambda g: g["date"]):
        dh = g["goals_against"] <= ga_avg
        os_ = g["goals_for"] <= gf_avg
        if dh and os_:
            cls = "offense-limited"
        elif not dh and not os_:
            cls = "defense-limited"
        elif dh and not os_:
            cls = "lost despite both"
        else:
            cls = "defense-limited"
        if abs(g["margin"]) == 1:
            cls += " (1-goal)"
        diag.append({**{k: g[k] for k in
                        ["date", "opponent", "goals_for", "goals_against",
                         "margin", "site"]},
                     "defense_held": dh, "offense_short": os_,
                     "classification": cls})
        print(f"    {g['date']:<10} {g['opponent']:<20} "
              f"{str(g['goals_for'])+'-'+str(g['goals_against']):>7} "
              f"{g['margin']:>+7} {str(dh):>9} {str(os_):>10} {cls:<22}")

    counts = defaultdict(int)
    for d in diag:
        counts[d["classification"].split(" (")[0]] += 1
    print("\n    classification counts             : " +
          ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))

    print(f"\n  Closest losses (where {target_wins} wins are cheapest)")
    close = sorted(losses, key=lambda g: abs(g["margin"]))
    print(f"    {'date':<10} {'opponent':<20} {'score':>7} "
          f"{'goals needed':>13}")
    for g in close:
        print(f"    {g['date']:<10} {g['opponent']:<20} "
              f"{str(g['goals_for'])+'-'+str(g['goals_against']):>7} "
              f"{abs(g['margin'])+1:>13}")
    for k in range(1, 5):
        n = sum(1 for g in losses if abs(g["margin"]) <= k)
        print(f"    losses within {k} goal(s)            : {n}")
    need = close[:target_wins]
    cheapest = sum(abs(g["margin"]) + 1 for g in need)
    print(f"\n    total goals to flip the {target_wins} closest  : {cheapest} "
          f"({', '.join(g['opponent'] for g in need)})")
    print(f"    that is {cheapest/len(games):.3f} goals per game across the season")

    print("\n  Possession battle: the four contested categories")
    cats = [("DRAW CONTROLS", "dc"), ("GROUND BALLS", "gb"),
            ("CAUSED TURNOVERS", "ct"), ("TURNOVERS", "to")]
    print(f"    {'category':<20} {'SYR':>7} {'OPP':>7} {'diff':>7} "
          f"{'SYR share':>10}")
    poss = {}
    for label, key in cats:
        pair = next((v for k, v in team_stats.items()
                     if k.strip().upper().startswith(label)), None)
        if pair:
            try:
                a, b = int(pair[0].replace(",", "")), int(pair[1].replace(",", ""))
            except ValueError:
                continue
        else:
            a, b = totals.get(key), opps.get(key)
        if a is None or b is None:
            continue
        share = a / (a + b) if (a + b) else None
        poss[label] = {"syr": a, "opp": b, "diff": a - b, "syr_share": share}
        # For turnovers, committing fewer is better, so the sign is inverted.
        note = "  (lower is better)" if label == "TURNOVERS" else ""
        print(f"    {label:<20} {a:>7} {b:>7} {a-b:>+7} "
              f"{'n/a' if share is None else f'{100*share:9.2f}%'}{note}")

    dc = poss.get("DRAW CONTROLS")
    if dc:
        total_draws = dc["syr"] + dc["opp"]
        print(f"\n  Draw control detail")
        print(f"    total draws contested             : {total_draws}")
        print(f"    won / lost                        : {dc['syr']} / {dc['opp']}")
        print(f"    win rate                          : "
              f"{100*dc['syr']/total_draws:.2f}%")
        print(f"    draws contested per game          : "
              f"{total_draws/len(games):.2f}")
        print(f"    deficit per game                  : "
              f"{(dc['opp']-dc['syr'])/len(games):+.2f}")

        print("\n    Extra possessions from a higher draw win rate")
        print(f"      {'target rate':>12} {'draws won':>10} "
              f"{'extra possessions':>18} {'extra per game':>15}")
        wr = {}
        for target in [0.42, 0.45, 0.50, 0.55]:
            won = target * total_draws
            extra = won - dc["syr"]
            wr[f"{target:.2f}"] = {"draws_won": won, "extra_possessions": extra,
                                   "extra_per_game": extra / len(games)}
            print(f"      {target:>11.0%} {won:>10.1f} {extra:>18.1f} "
                  f"{extra/len(games):>15.2f}")

        # Conversion is left as an explicit assumption grid: the document has no
        # possession count, so any single goals-per-possession constant would be
        # invented rather than measured.
        print("\n    Goals implied by those extra possessions")
        print("      The document contains no possession totals, so scoring")
        print("      efficiency per possession cannot be derived from it. The")
        print("      grid below spans plausible values; pick one explicitly.")
        print(f"      {'goals/poss':>11}" +
              "".join(f"{f'@{t:.0%}':>12}" for t in [0.42, 0.45, 0.50, 0.55]))
        grid = {}
        for gpp in [0.20, 0.25, 0.30, 0.35]:
            row = []
            for t in [0.42, 0.45, 0.50, 0.55]:
                extra = t * total_draws - dc["syr"]
                row.append(extra * gpp)
            grid[f"{gpp:.2f}"] = row
            print(f"      {gpp:>11.2f}" + "".join(f"{v:>12.1f}" for v in row))
        print(f"      For reference, goals needed to flip the "
              f"{target_wins} closest losses: {cheapest}")

    print("\n  Shooting efficiency: is finishing the constraint")
    tg, tsh = totals.get("g"), totals.get("sh")
    og, osh = opps.get("g"), opps.get("sh")
    if tg and tsh:
        print(f"    team shooting pct                 : {tg/tsh:.4f} "
              f"({tg}/{tsh})")
    if og and osh:
        print(f"    opponent shooting pct             : {og/osh:.4f} "
              f"({og}/{osh})")
    if tg and tsh and og and osh:
        print(f"    difference                        : "
              f"{tg/tsh - og/osh:+.4f}")
        print(f"    shot volume advantage             : {tsh - osh:+d} "
              f"({tsh} vs {osh})")

    print("\n  Quarter scoring profile (where the scoring is lost)")
    goals_t = tables.get("Goals by Period", {})
    idx = {lab: i for i, lab in enumerate(PERIOD_LABELS)}
    if goals_t.get("Syracuse"):
        for q in ["1st", "2nd", "3rd", "4th"]:
            sg = goals_t["Syracuse"][idx[q]]
            og_ = goals_t["Opponents"][idx[q]] if goals_t.get("Opponents") else None
            print(f"    {q:<5} SYR {sg:>4} ({sg/len(games):.2f}/game)   "
                  f"OPP {og_ if og_ is not None else 'n/a':>4}")

    print("\n  Candidate players for development (SH >= 20)")
    real = [p for p in players if not p["is_team_row"]]
    team_pct = tg / tsh if tg and tsh else None
    print(f"    {'player':<24} {'GP':>4} {'G':>4} {'SH':>5} {'sh%':>7} "
          f"{'vs team':>8} {'SH/GP':>7} {'A':>4} {'DC':>4} {'GB':>4} {'CT':>4}")
    cands = []
    for p in sorted([p for p in real if p["sh"] >= 20], key=lambda p: -(p["g"]/p["sh"])):
        pct = p["g"] / p["sh"]
        rec = {"name": p["name"], "number": p["number"], "gp": p["gp"],
               "g": p["g"], "sh": p["sh"], "shot_pct": pct,
               "vs_team_pct": (pct - team_pct) if team_pct else None,
               "shots_per_game": p["sh"] / p["gp"] if p["gp"] else None,
               "a": p["a"], "dc": p["dc"], "gb": p["gb"], "ct": p["ct"]}
        cands.append(rec)
        print(f"    {p['name']:<24} {p['gp']:>4} {p['g']:>4} {p['sh']:>5} "
              f"{pct:>7.3f} "
              f"{(pct-team_pct if team_pct else 0):>+8.3f} "
              f"{(p['sh']/p['gp'] if p['gp'] else 0):>7.2f} "
              f"{p['a']:>4} {p['dc']:>4} {p['gb']:>4} {p['ct']:>4}")

    if team_pct and cands:
        best = cands[0]
        print(f"\n  Shot reallocation arithmetic (no new possessions)")
        print(f"    moving shots from a team-average shooter ({team_pct:.3f}) "
              f"to {best['name']} ({best['shot_pct']:.3f})")
        print(f"      {'shots moved':>12} {'goals gained':>13}")
        realloc = {}
        for n in [10, 20, 30, 40, 50]:
            gain = n * (best["shot_pct"] - team_pct)
            realloc[n] = gain
            print(f"      {n:>12} {gain:>13.2f}")
        print("    Reallocation is zero-sum on volume; only added possessions "
              "raise total shots.")

    print("\n  Draw control concentration (single point of failure check)")
    dc_team = totals.get("dc")
    for p in sorted(real, key=lambda p: -p["dc"])[:6]:
        if p["dc"] == 0:
            continue
        print(f"    {p['name']:<24} DC={p['dc']:>4}  "
              f"{100*p['dc']/dc_team if dc_team else 0:>5.1f}% of team")
    top_dc = max(real, key=lambda p: p["dc"])
    rest = (dc_team - top_dc["dc"]) if dc_team else None
    print(f"    leader {top_dc['name']} vs everyone else : "
          f"{top_dc['dc']} vs {rest}")

    print("\n  What the document cannot support")
    for m in ["possession counts (so per-possession efficiency is unmeasurable)",
              "shot location or quality", "assist-to-shot chains",
              "minutes for field players (fatigue is untestable)",
              "opponent strength adjustment",
              "which unit was on the field for any given goal"]:
        print(f"    - {m}")

    return {
        "target_wins": target_wins,
        "goals_for_per_game": gf_avg, "goals_against_per_game": ga_avg,
        "loss_diagnosis": diag,
        "classification_counts": dict(counts),
        "closest_losses": [{"opponent": g["opponent"], "date": g["date"],
                            "score": f"{g['goals_for']}-{g['goals_against']}",
                            "margin": g["margin"],
                            "goals_needed": abs(g["margin"]) + 1}
                           for g in close],
        "goals_to_flip_target": cheapest,
        "possession_battle": poss,
        "draw_rate_scenarios": wr if dc else None,
        "draw_goal_grid": grid if dc else None,
        "team_shot_pct": team_pct,
        "opponent_shot_pct": (og / osh) if og and osh else None,
        "development_candidates": cands,
        "reallocation_goals": realloc if (team_pct and cands) else None,
    }


# ===========================================================================
# MAIN
# ===========================================================================
QUESTIONS = {
    1: "How many games did this team play this season?",
    2: "Which player scored the most goals?",
    3: "What was the team's average margin of victory in wins?",
    4: "Which game had the highest combined score?",
    5: "Who would you classify as the top performer this season?",
    6: "What was the team's most and least dominated quarter?",
    7: "Who would you give the fair play award to? How would you judge this metric?",
    8: ("As a coach, if I wanted to win two more games this coming season, "
        "should I focus on offense or defense? And if so, what is the one "
        "player I should work with to be a game changer, and why?"),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", nargs="?", default="cume.pdf",
                    help="path to the statistics PDF (ground truth)")
    ap.add_argument("--question", "-q", type=int, action="append",
                    choices=sorted(QUESTIONS),
                    help="run only these questions (repeatable)")
    ap.add_argument("--json", dest="json_out", default=None,
                    help="write all computed results to this JSON path")
    ap.add_argument("--dump-lines", action="store_true",
                    help="print the extracted column lines and exit")
    ap.add_argument("--target-wins", type=int, default=2,
                    help="Q8: how many additional wins to plan for (default 2)")
    ap.add_argument("--no-integrity", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.exists(args.pdf):
        print(f"!! file not found: {args.pdf}", file=sys.stderr)
        here = sorted(glob.glob("*.pdf"))
        if here:
            print(f"   PDFs in the current directory ({os.getcwd()}):",
                  file=sys.stderr)
            for f in here:
                print(f"     {f}", file=sys.stderr)
        return 1

    try:
        left, right, raw = extract_lines(args.pdf)
    except Exception as exc:
        print(f"!! could not read {args.pdf}: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        return 1

    if args.dump_lines:
        print("=" * 78)
        print("RAW ROWS  (top | left column | right column)")
        print("=" * 78)
        for top, l, r in raw:
            print(f"{top:7.1f} | {l[:60]:<60} | {r[:70]}")
        return 0

    games = parse_games(left)
    players, totals, opps = parse_players(right)
    goalies = parse_goalies(right)
    tables = parse_period_tables(right)
    team_stats = parse_team_stats(left)

    print("=" * 78)
    print("GROUND TRUTH EXTRACTION")
    print("=" * 78)
    print(f"  source file        : {args.pdf}")
    title = next((l for l in raw if "Lacrosse" in (l[1] + l[2])), None)
    if title:
        print(f"  document title     : {(title[1] + ' ' + title[2]).strip()}")
    asof = next(((r[1] + ' ' + r[2]).strip() for r in raw
                 if "as of" in (r[1] + r[2]).lower()), None)
    if asof:
        print(f"  as-of line         : {asof}")
    print(f"  rows extracted     : {len(raw)}")
    print(f"  games parsed       : {len(games)}")
    print(f"  player rows parsed : {len(players)} "
          f"({sum(1 for p in players if p['is_team_row'])} team row)")
    print(f"  goalie rows parsed : {len(goalies)}")
    print(f"  period tables      : {list(tables)}")
    print(f"  team stat labels   : {len(team_stats)}")

    results = {
        "source_pdf": args.pdf,
        "n_games_parsed": len(games),
        "games": games,
        "players": players,
        "team_totals_row": totals,
        "opponent_totals_row": opps,
        "goalies": goalies,
        "period_tables": tables,
        "team_statistics": team_stats,
    }

    if not args.no_integrity:
        print()
        print("-" * 78)
        print("EXTRACTION INTEGRITY CHECKS")
        print("-" * 78)
        checks = check_integrity(games, players, totals, opps, tables)
        for name, ok, detail in checks:
            print(f"  [{'PASS' if ok else 'FAIL'}] {name:<52} {detail}")
        failed = [c for c in checks if not c[1]]
        print(f"\n  {len(checks) - len(failed)}/{len(checks)} passed")
        if failed:
            print("  WARNING: extraction is not fully consistent with the "
                  "document's own totals. Figures below may be unreliable.")
        results["integrity_checks"] = [
            {"check": n, "passed": ok, "detail": d} for n, ok, d in checks]

    wanted = sorted(set(args.question)) if args.question else sorted(QUESTIONS)
    fns = {
        1: lambda: q1_games_played(games, players, totals, goalies),
        2: lambda: q2_top_scorer(players, totals),
        3: lambda: q3_margin_of_victory(games),
        4: lambda: q4_highest_combined(games),
        5: lambda: q5_top_performer(players, totals, goalies, games, team_stats),
        6: lambda: q6_quarter_dominance(tables),
        7: lambda: q7_fair_play(players, totals, opps, team_stats),
        8: lambda: q8_offense_or_defense(games, players, totals, opps,
                                         team_stats, tables,
                                         target_wins=args.target_wins),
    }
    for n in wanted:
        results[f"q{n}"] = {"question": QUESTIONS[n], "result": fns[n]()}

    print()
    print("=" * 78)
    print("END")
    print("=" * 78)

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=2, default=str)
        print(f"results written to {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
