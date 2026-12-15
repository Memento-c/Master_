"""Powerplay predictor.

Svenska Spel Powerplay: 8 hockey matches, sign 1 / X / 2 on the result after
regular time (60 minutes). Only 8 out of 8 pays, and the payout is shared by
everyone who hit, so picking signs the public overlooks matters.

This script:
  1. Turns bookmaker odds into fair probabilities (bookmaker margin removed).
  2. Nudges them for form, injuries and back-to-back games.
  3. Compares them with public opinion (the "streck" percentages).
  4. Builds a system within a row budget, leaning a little towards value
     ("gamble a bit but not too much"), and points out one upset candidate.

Standard library only. Usage:
    python powerplay/predictor.py powerplay/example_round.json
    python powerplay/predictor.py round.json --max-rows 48 --gamble 0.5
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from dataclasses import dataclass, field

SIGNS = ("1", "X", "2")

# How strongly each factor moves the home-vs-away balance, in log-odds.
# Kept small on purpose: bookmaker odds already price most of this in, so the
# adjustments only matter when your info is fresher than the market's.
FORM_WEIGHT = 0.06        # per point of difference in last-5 points (0-10 scale)
INJURY_WEIGHT = 0.12      # per "impact point" of missing players (0-3 per team)
BACK_TO_BACK_PENALTY = 0.15  # team that played yesterday
DRAW_SHRINK_PER_GAP = 0.15   # a lopsided match makes a 60-minute draw less likely


@dataclass
class Match:
    number: int
    home: str
    away: str
    odds: dict            # {"1": 2.10, "X": 4.20, "2": 3.10}
    public: dict          # {"1": 55, "X": 15, "2": 30}  percent
    home_form: float = 5  # points in last 5 games, 0-10 (win=2, OT loss=1)
    away_form: float = 5
    home_injuries: float = 0  # 0 none, 1 depth player, 2 key player, 3 several key players / starting goalie
    away_injuries: float = 0
    home_back_to_back: bool = False
    away_back_to_back: bool = False
    note: str = ""
    checkup: str = ""   # what a later re-check found
    result: str = ""    # "1", "X" or "2" once the game is over
    prob: dict = field(default_factory=dict)
    market: dict = field(default_factory=dict)

    @property
    def label(self) -> str:
        return f"{self.number}. {self.home} - {self.away}"


def fair_probabilities(odds: dict) -> dict:
    """Implied probabilities with the bookmaker margin removed."""
    raw = {s: 1.0 / float(odds[s]) for s in SIGNS}
    total = sum(raw.values())
    return {s: raw[s] / total for s in SIGNS}


def normalise_public(public: dict) -> dict:
    total = sum(float(public[s]) for s in SIGNS)
    return {s: max(float(public[s]) / total, 0.005) for s in SIGNS}


def adjust(match: Match) -> dict:
    """Shift the market probabilities for form, injuries and back-to-backs."""
    p = fair_probabilities(match.odds)
    match.market = dict(p)

    shift = 0.0
    shift += FORM_WEIGHT * (match.home_form - match.away_form)
    shift += INJURY_WEIGHT * (match.away_injuries - match.home_injuries)
    if match.home_back_to_back:
        shift -= BACK_TO_BACK_PENALTY
    if match.away_back_to_back:
        shift += BACK_TO_BACK_PENALTY

    # Move the 1-vs-2 split in log-odds space, keep the draw share for now.
    log_ratio = math.log(p["1"] / p["2"]) + shift
    home_share = 1.0 / (1.0 + math.exp(-log_ratio))

    # A bigger mismatch makes a draw after 60 minutes a bit less likely.
    draw = p["X"] * math.exp(-DRAW_SHRINK_PER_GAP * abs(shift))
    decisive = 1.0 - draw
    match.prob = {"1": decisive * home_share, "X": draw, "2": decisive * (1 - home_share)}
    return match.prob


def build_system(matches: list[Match], max_rows: int, gamble: float) -> dict:
    """Pick signs per match within max_rows.

    Each sign is weighted by p * (p / public) ** gamble.
      gamble = 0   -> maximise the chance of 8 correct.
      gamble = 1   -> maximise expected payout (value against the public).
    Every mix of spikes, half guards and full guards that fits the budget
    is tried, and the one covering the most weight wins.
    """
    pub = {m.number: normalise_public(m.public) for m in matches}

    def weight(m: Match, s: str) -> float:
        return m.prob[s] * (m.prob[s] / pub[m.number][s]) ** gamble

    # For each match the best 1, 2 or 3 signs are simply the top ones by
    # weight, so trying every mix of spikes and guards is only 3**n systems.
    ranked = {m.number: sorted(SIGNS, key=lambda s: -weight(m, s)) for m in matches}
    gains = {m.number: [math.log(sum(weight(m, s) for s in ranked[m.number][:k]))
                        for k in (1, 2, 3)] for m in matches}

    best = None
    for sizes in itertools.product((1, 2, 3), repeat=len(matches)):
        n_rows = math.prod(sizes)
        if n_rows > max_rows:
            continue
        score = sum(gains[m.number][k - 1] for m, k in zip(matches, sizes))
        if best is None or (score, -n_rows) > (best[0], -best[1]):
            best = (score, n_rows, sizes)
    if best is None:
        raise ValueError("max_rows must be at least 1")

    picks = {m.number: sorted(ranked[m.number][:k], key=SIGNS.index)
             for m, k in zip(matches, best[2])}

    def rows() -> int:
        return best[1]

    hit = math.prod(sum(m.prob[s] for s in picks[m.number]) for m in matches)
    public_hit = math.prod(sum(pub[m.number][s] for s in picks[m.number]) for m in matches)
    return {"picks": picks, "rows": rows(), "hit_chance": hit, "public_share": public_hit}


def upset_candidate(matches: list[Match]) -> tuple[Match, str, float] | None:
    """The non-favourite sign with the best value against the public.

    Only signs with at least a 20% chance count: an outlier, not a lottery ticket.
    """
    best = None
    for m in matches:
        favourite = max(SIGNS, key=lambda s: m.prob[s])
        pub = normalise_public(m.public)
        for s in SIGNS:
            if s == favourite or m.prob[s] < 0.20:
                continue
            value = m.prob[s] / pub[s]
            if best is None or value > best[2]:
                best = (m, s, value)
    return best


def load_round(path: str) -> list[Match]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    matches = [Match(number=i + 1, **row) for i, row in enumerate(data["matches"])]
    if len(matches) != 8:
        print(f"Note: Powerplay has 8 matches, this file has {len(matches)}.", file=sys.stderr)
    return matches


def pct(x: float) -> str:
    return f"{100 * x:4.0f}%"


def report(matches: list[Match], system: dict, upset) -> str:
    lines = []
    lines.append("Match                               Model 1/X/2         Market 1/X/2        Public 1/X/2        Value 1/X/2")
    for m in matches:
        pub = normalise_public(m.public)
        model = " ".join(pct(m.prob[s]) for s in SIGNS)
        market = " ".join(pct(m.market[s]) for s in SIGNS)
        public = " ".join(pct(pub[s]) for s in SIGNS)
        value = " ".join(f"{m.prob[s] / pub[s]:4.2f}" for s in SIGNS)
        lines.append(f"{m.label[:35]:35} {model}    {market}    {public}    {value}")
    lines.append("")
    lines.append("Value above 1.00 means the public plays that sign less than its real chance.")
    lines.append("")
    lines.append(f"System: {system['rows']} rows")
    for m in matches:
        signs = "".join(system["picks"][m.number])
        kind = {1: "spike", 2: "half guard", 3: "full guard"}[len(signs)]
        lines.append(f"  {m.label[:35]:35} {signs:4} ({kind})")
    lines.append("")
    lines.append(f"Chance that the system hits 8/8: {100 * system['hit_chance']:.1f}%")
    lines.append(f"Share of the public's rows covered by the system: {100 * system['public_share']:.1f}%")
    ratio = system["hit_chance"] / system["public_share"] if system["public_share"] else 0
    lines.append(f"Hit chance / public share: {ratio:.2f} (above 1 means a better payout than average if it hits)")
    if upset:
        m, s, value = upset
        lines.append("")
        lines.append(f"Upset candidate: {m.label} sign {s}: model {pct(m.prob[s]).strip()}, "
                     f"public {pct(normalise_public(m.public)[s]).strip()}, value {value:.2f}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Powerplay predictor")
    parser.add_argument("round_file", help="JSON file with the 8 matches")
    parser.add_argument("--max-rows", type=int, default=36, help="row budget (default 36)")
    parser.add_argument("--gamble", type=float, default=0.35,
                        help="0 = safest, 1 = chase value against the public (default 0.35)")
    args = parser.parse_args(argv)

    matches = load_round(args.round_file)
    for m in matches:
        adjust(m)
    system = build_system(matches, args.max_rows, args.gamble)
    print(report(matches, system, upset_candidate(matches)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
