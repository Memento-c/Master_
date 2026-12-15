"""Build the Powerplay Strike web page for one round.

Usage:
    python powerplay/build_site.py powerplay/rounds/2026-12-15.json powerplay/site/index.html

Reads the round file (matches, the systems played, the checkup notes), runs the
predictor on it and writes one self-contained HTML page.
"""

from __future__ import annotations

import html
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import predictor as pp  # noqa: E402

SITE_TITLE = "Anthony's & Angelica's Powerplay Strike"

CSS = """
:root {
  /* Layout: one centred column, rink markings (blue line, red line, blue line) as the only ornament. */
  --ice: #EEF3F7;
  --sheet: #FFFFFF;
  --ink: #0E2238;
  --muted: #55677A;
  --line: #D3DEE7;
  --home: #1F5FA8;
  --away: #C8102E;
  --draw: #8696A6;
  --good: #1E7B4F;
  --warn: #9A5B00;
  --font-display: "Barlow Condensed", "Arial Narrow", "Helvetica Neue", Arial, sans-serif;
  --font-body: "Barlow", "Helvetica Neue", Arial, sans-serif;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --ice: #0B1622; --sheet: #13212F; --ink: #E8EFF5; --muted: #98A9B9; --line: #26394C;
    --home: #6FA8E6; --away: #F0627A; --draw: #6F8193; --good: #5CC592; --warn: #E0A63F;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --ice: #0B1622; --sheet: #13212F; --ink: #E8EFF5; --muted: #98A9B9; --line: #26394C;
  --home: #6FA8E6; --away: #F0627A; --draw: #6F8193; --good: #5CC592; --warn: #E0A63F;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--ice); color: var(--ink);
  font-family: var(--font-body); font-size: 16px; line-height: 1.5;
  font-variant-numeric: tabular-nums;
}
.wrap { max-width: 880px; margin: 0 auto; padding: 28px 16px 56px; display: flex; flex-direction: column; gap: 28px; }
h1, h2, h3 { font-family: var(--font-display); text-wrap: balance; margin: 0; line-height: 1.05; }
h1 { font-size: clamp(2.1rem, 7vw, 3.4rem); font-weight: 700; text-transform: uppercase; letter-spacing: 0.01em; }
h2 { font-size: 1.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; }
h3 { font-size: 1.35rem; font-weight: 600; }
p { margin: 0; max-width: 65ch; }
a { color: var(--home); }
a:focus-visible { outline: 2px solid var(--away); outline-offset: 2px; }
.masthead { display: flex; flex-direction: column; gap: 10px; }
.kicker { font-family: var(--font-display); font-size: 1.05rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); }
.rink { display: grid; grid-template-columns: 1fr 6px 1fr 6px 1fr; height: 6px; margin-top: 6px; }
.rink i { display: block; }
.rink i:nth-child(1), .rink i:nth-child(3), .rink i:nth-child(5) { background: var(--line); height: 2px; align-self: center; }
.rink i:nth-child(2), .rink i:nth-child(4) { background: var(--home); }
.rink i:nth-child(3) { background: var(--away); height: 6px; }
.lede { color: var(--muted); }
.tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.tile { background: var(--sheet); border: 1px solid var(--line); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 2px; }
.tile .label { font-size: 0.82rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
.tile .big { font-family: var(--font-display); font-size: 2rem; font-weight: 700; line-height: 1.1; }
.tile .sub { font-size: 0.88rem; color: var(--muted); }
section { display: flex; flex-direction: column; gap: 14px; }
.matches { display: flex; flex-direction: column; gap: 12px; }
.match { background: var(--sheet); border: 1px solid var(--line); border-radius: 6px; padding: 16px; display: grid; grid-template-columns: 1fr auto; gap: 14px 20px; }
.match-head { display: flex; gap: 12px; align-items: baseline; min-width: 0; }
.num { font-family: var(--font-display); font-size: 1.5rem; font-weight: 700; color: var(--muted); }
.teams { min-width: 0; }
.teams h3 span { color: var(--muted); font-weight: 500; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.chip { font-size: 0.78rem; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--line); color: var(--muted); white-space: nowrap; }
.chip.warn { border-color: var(--warn); color: var(--warn); }
.chip.good { border-color: var(--good); color: var(--good); }
.coupons { display: flex; flex-direction: column; gap: 6px; align-items: flex-end; }
.coupon { display: flex; align-items: center; gap: 8px; }
.coupon .name { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
.signs { display: flex; gap: 4px; }
.sign { width: 34px; height: 34px; display: grid; place-items: center; border: 1.5px solid var(--line); border-radius: 4px; font-family: var(--font-display); font-size: 1.15rem; font-weight: 600; color: var(--muted); }
.sign.on { background: var(--ink); border-color: var(--ink); color: var(--sheet); }
.bars { grid-column: 1 / -1; display: grid; grid-template-columns: auto 1fr; gap: 6px 10px; align-items: center; }
.bars .lab { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
.bar { display: flex; height: 24px; border-radius: 3px; overflow: hidden; gap: 2px; }
.bar.thin { height: 16px; }
.seg { display: grid; place-items: center; color: #fff; font-size: 0.82rem; font-weight: 600; min-width: 0; white-space: nowrap; }
.bar.thin .seg { font-size: 0.72rem; }
.seg.h { background: var(--home); } .seg.x { background: var(--draw); } .seg.a { background: var(--away); }
:root[data-theme="dark"] .seg { color: #0B1622; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) .seg { color: #0B1622; } }
.why { grid-column: 1 / -1; display: flex; flex-direction: column; gap: 6px; font-size: 0.95rem; }
.why .tag { font-weight: 600; }
.legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 0.85rem; color: var(--muted); }
.legend b { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; }
.check { background: var(--sheet); border: 1px solid var(--line); border-radius: 6px; }
.check-row { display: grid; grid-template-columns: 150px 1fr; gap: 4px 16px; padding: 12px 16px; border-top: 1px solid var(--line); }
.check-row:first-child { border-top: 0; }
.check-row .what { font-weight: 600; }
.check-row .state { font-size: 0.82rem; color: var(--good); }
.check-row .state.warn { color: var(--warn); }
.verdict { border-left: 4px solid var(--away); padding: 4px 0 4px 16px; display: flex; flex-direction: column; gap: 8px; }
.sources { font-size: 0.88rem; color: var(--muted); display: flex; flex-wrap: wrap; gap: 4px 14px; }
footer { font-size: 0.85rem; color: var(--muted); border-top: 1px solid var(--line); padding-top: 16px; }
@media (max-width: 640px) {
  .tiles { grid-template-columns: repeat(2, 1fr); }
  .match { grid-template-columns: 1fr; }
  .coupons { align-items: flex-start; }
  .check-row { grid-template-columns: 1fr; }
}
"""


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def pct(x: float) -> str:
    return f"{round(100 * x)}%"


def bar(values: dict, thin: bool = False) -> str:
    segs = []
    for sign, cls in zip(pp.SIGNS, ("h", "x", "a")):
        width = max(values[sign] * 100, 9)
        segs.append(f'<div class="seg {cls}" style="flex:{width:.1f}">{pct(values[sign])}</div>')
    return f'<div class="bar{" thin" if thin else ""}">{"".join(segs)}</div>'


def sign_boxes(picked: str) -> str:
    out = []
    for sign in pp.SIGNS:
        on = " on" if sign in picked else ""
        out.append(f'<span class="sign{on}">{sign}</span>')
    return f'<span class="signs" aria-label="Played: {esc(" ".join(picked))}">{"".join(out)}</span>'


def hit_chance(matches, signs) -> float:
    return math.prod(sum(m.prob[c] for c in picked) for m, picked in zip(matches, signs))


def build(round_path: str) -> str:
    with open(round_path, encoding="utf-8") as f:
        data = json.load(f)
    matches = pp.load_round(round_path)
    for m in matches:
        pp.adjust(m)
    played = data.get("_played", [])
    meta = data.get("_site", {})
    checkup = data.get("_checkup", {})
    upset = pp.upset_candidate(matches)

    total = sum(p["rows"] * p["stake_per_row_kr"] for p in played)
    names = meta.get("coupon_names", ["Main", "Gamble", "Third", "Fourth"])

    tiles = [f'<div class="tile"><span class="label">Total stake</span><span class="big">{total} kr</span>'
             f'<span class="sub">{len(played)} coupons</span></div>']
    for name, p in zip(names, played):
        tiles.append(
            f'<div class="tile"><span class="label">{esc(name)} coupon</span>'
            f'<span class="big">{pct_1(hit_chance(matches, p["signs"]))}</span>'
            f'<span class="sub">chance of 8 of 8 · {p["rows"]} rows × {p["stake_per_row_kr"]} kr</span></div>')
    if upset:
        m, s, _ = upset
        side = {"1": m.home, "X": "Draw", "2": m.away}[s]
        tiles.append(
            f'<div class="tile"><span class="label">Outlier pick</span><span class="big">{esc(short(side))}</span>'
            f'<span class="sub">match {m.number}, sign {s} · model {pct(m.prob[s])}, public {pct(pp.normalise_public(m.public)[s])}</span></div>')

    cards = []
    for i, m in enumerate(matches):
        pub = pp.normalise_public(m.public)
        chips = []
        if m.home_back_to_back:
            chips.append(f'<span class="chip warn">{esc(short(m.home))} played yesterday</span>')
        if m.away_back_to_back:
            chips.append(f'<span class="chip warn">{esc(short(m.away))} played yesterday</span>')
        for s in pp.SIGNS:
            if m.prob[s] >= 0.2 and m.prob[s] / pub[s] >= 1.3:
                chips.append(f'<span class="chip good">Sign {s} underplayed by the public</span>')
        if m.result:
            chips.append(f'<span class="chip">Final after 60 min: {esc(m.result)}</span>')
        coupons = "".join(
            f'<div class="coupon"><span class="name">{esc(name)}</span>{sign_boxes(p["signs"][i])}</div>'
            for name, p in zip(names, played))
        why = f'<p><span class="tag">Why:</span> {esc(m.note)}</p>' if m.note else ""
        chk = f'<p><span class="tag">Checkup:</span> {esc(m.checkup)}</p>' if m.checkup else ""
        cards.append(f"""
<article class="match">
  <div class="match-head"><span class="num">{m.number}</span>
    <div class="teams"><h3>{esc(m.home)} <span>vs</span> {esc(m.away)}</h3>
    <div class="chips">{"".join(chips)}</div></div></div>
  <div class="coupons">{coupons}</div>
  <div class="bars"><span class="lab">Model</span>{bar(m.prob)}<span class="lab">Public</span>{bar(pub, thin=True)}</div>
  <div class="why">{why}{chk}</div>
</article>""")

    rows = []
    for item in meta.get("brief", []):
        cls = " warn" if item.get("state", "").lower().startswith(("partly", "open")) else ""
        rows.append(f'<div class="check-row"><div><div class="what">{esc(item["what"])}</div>'
                    f'<div class="state{cls}">{esc(item["state"])}</div></div><p>{esc(item["finding"])}</p></div>')
    verdict = "".join(f"<p>{esc(line)}</p>" for line in meta.get("verdict", []))
    sources = "".join(f'<a href="{esc(u)}">{esc(t)}</a>' for t, u in meta.get("sources", []))

    description = ("A hockey betting sheet for Svenska Spel Powerplay. It shows one round of eight matches with the "
                   "signs played on each coupon, the model's chances next to the public's, and a checkup of form, "
                   "injuries and back-to-back games. A read-only page styled like a rink-side scoreboard.")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(SITE_TITLE)}</title>
<meta name="claude:search" content="{esc(description)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&amp;family=Barlow+Condensed:wght@500;600;700&amp;display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="masthead">
    <span class="kicker">{esc(meta.get("kicker", "Powerplay"))}</span>
    <h1>{esc(SITE_TITLE)}</h1>
    <div class="rink" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
    <p class="lede">{esc(meta.get("lede", ""))}</p>
  </header>

  <div class="tiles">{"".join(tiles)}</div>

  <section>
    <h2>The coupon</h2>
    <div class="legend"><span><b style="background:var(--home)"></b>1 home win</span><span><b style="background:var(--draw)"></b>X draw after 60 minutes</span><span><b style="background:var(--away)"></b>2 away win</span><span>Dark boxes are the signs played</span></div>
    <div class="matches">{"".join(cards)}</div>
  </section>

  <section>
    <h2>Checkup against the brief</h2>
    <p class="lede">{esc(checkup.get("note", ""))}</p>
    <div class="check">{"".join(rows)}</div>
  </section>

  <section>
    <h2>Honest verdict</h2>
    <div class="verdict">{verdict}</div>
  </section>

  <footer>
    <div class="sources">Sources: {sources}</div>
    <p style="margin-top:10px">Chances are model estimates built on bookmaker odds, not promises. Only 8 of 8 pays. Play for fun.</p>
  </footer>
</div>
</body>
</html>
"""


def pct_1(x: float) -> str:
    return f"{100 * x:.1f}%"


def short(team: str) -> str:
    """Last word of the team name, except for two-word nicknames."""
    for nick in ("Blue Jackets", "Red Wings", "Maple Leafs", "Golden Knights"):
        if team.endswith(nick):
            return nick
    return team.split()[-1]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__)
        return 2
    page = build(argv[0])
    os.makedirs(os.path.dirname(os.path.abspath(argv[1])), exist_ok=True)
    with open(argv[1], "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {argv[1]} ({len(page)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
