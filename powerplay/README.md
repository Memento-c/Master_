# Powerplay predictor

A small tool for Svenska Spel's Powerplay: 8 hockey matches, sign 1 / X / 2 on
the result after 60 minutes, and only 8 out of 8 pays.

It starts from the bookmaker odds, adjusts them for form, injuries and
back-to-back games, compares the result with public opinion, and suggests a
system that fits your row budget, plus one upset candidate.

Needs only Python 3.9 or newer, with no extra packages.

## Filling in a round

Copy `example_round.json` (made-up teams and numbers) and fill in each match:

| Field | What to put |
|---|---|
| `odds` | Bookmaker odds for 1, X and 2 (regular time) |
| `public` | Public % per sign from the Svenska Spel coupon (streck) |
| `home_form`, `away_form` | Points in the last 5 games, 0 to 10 (win 2, OT/SO loss 1) |
| `home_injuries`, `away_injuries` | 0 none, 1 depth player, 2 key player, 3 several key players or the starting goalie |
| `home_back_to_back`, `away_back_to_back` | `true` if the team played the day before |
| `note` | Optional free text |

## Running it

```bash
python powerplay/predictor.py powerplay/example_round.json
python powerplay/predictor.py my_round.json --max-rows 48 --gamble 0.5
```

* `--max-rows` is your row budget (default 36). Cost is rows times your stake per row.
* `--gamble` goes from 0 (just maximise the chance of 8/8) to 1 (chase value
  against the public). The default, 0.35, gambles a bit but not too much.

## Reading the output

* **Value** above 1.00 means the public plays that sign less than its real chance.
  Those signs pay better when they come in.
* **Hit chance / public share** above 1 means the system is less crowded than
  its chances deserve, so a hit should pay above average.
* **Upset candidate** is the non-favourite sign, with at least a 20% chance,
  that the public underrates the most.

## Honest limits

The odds already include most of what is known, so the adjustments are kept
small and the weights at the top of `predictor.py` are educated guesses, not
fitted on past results. Hitting 8/8 is hard even with a good system. Play for
fun, with money you're fine losing.

## The web page

`site/index.html` is the Powerplay Strike page: a single file where the eight
matches and up to three tickets are typed in and the same maths as
`predictor.py` runs in the browser. Published as a Claude artifact, it saves
the round for everyone it is shared with, can read a coupon screenshot and can
look up form and injuries. Opened as a plain file it saves on that device only.
