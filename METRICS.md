# Metrics

Operational definitions for the three qualitative metrics used in
[`PROMPT_LOG.md`](PROMPT_LOG.md), followed by the descriptive choices that make
the factual verdicts checkable.

Every figure here comes from `ground_truth.json`, produced by
`src/lacrosse_ground_truth.py`. Each section names the flag that regenerates it.

**These definitions were written after the baseline.** Neither model was given
them. Both were asked cold and invented their own criteria, which is why the two
disagree on prompt 7 and why both answered prompt 8 against a cutoff they never
stated. Whether a model applies a supplied definition faithfully or drifts back
to its own assumptions is therefore still an open question in this submission.

---

# Part 1: Qualitative metrics

## 1. Top performer

*Prompt 5.* Regenerate with `-q 5`.

**The problem.** Goals, assists, ground balls, draw controls and caused
turnovers are all counted in different units and at different frequencies. A
player with 44 goals and one with 57 caused turnovers cannot be compared
directly.

**The definition.** Convert each category to how far above or below team average
a player sits, measured in standard deviations, then add the categories
together. Offense is goals, assists, points and game-winning goals. Defense is
ground balls, draw controls and caused turnovers. Turnovers and fouls are
subtracted as a penalty. Categories are unweighted.

| Player | Total | Offense | Defense | Penalty |
| --- | --- | --- | --- | --- |
| Guzik | **10.90** | 8.69 | 5.19 | 2.98 |
| Trinkaus | 8.78 | 11.14 | -0.14 | 2.22 |
| Muchnick | 4.35 | 4.75 | 1.34 | 1.74 |
| Rich | 3.53 | 6.45 | -1.01 | 1.90 |
| Cotter | 2.53 | 2.26 | 0.78 | 0.50 |

**How sensitive it is.** The winner changes with what you count.

| What you count | Winner | Runner-up |
| --- | --- | --- |
| Offense only | **Trinkaus** (11.14) | Guzik (8.69) |
| Defense only | **Guzik** (5.19) | Vogelman (1.53) |
| Offense and defense | **Guzik** (13.88) | Trinkaus (11.00) |
| Offense and defense, minus turnovers and fouls | **Guzik** (10.90) | Trinkaus (8.78) |

Score only what a forward does and Trinkaus wins. Include anything else and
Guzik does, on the strength of 73 draw controls out of the team's 156, a 46.8%
share and the most concentrated hold on any category on the roster.

**What it cannot capture.** Adding standard deviations treats every category as
equally important, which is a choice rather than a fact. It rewards volume, so a
player who takes 118 shots at league-average accuracy outranks a more efficient
player with fewer. It is blind to position: a goalkeeper and an attacker are
scored on the same scale. And the document has no minutes for field players, so
none of it is rate-adjusted for time on the field.

## 2. Fair play

*Prompt 7.* Regenerate with `-q 7`.

**The problem.** Fair play is about conduct and this document has no conduct
data. There is no card, ejection, suspension or penalty column anywhere in it.
Fouls are the only discipline field, and they measure something else: the
correlation between fouls and caused turnovers is **+0.956**, and between fouls
and games played **+0.492**. Defenders foul because they defend, and players
foul more when they play more. Sorting the foul column ascending therefore
rewards sitting on the bench.

**The definition.** Fouls per game rather than total fouls, to remove the
playing-time effect. A minimum-appearance floor, to exclude players with too
little exposure to have been tested. A role adjustment alongside, caused
turnovers divided by fouls, restricted to players with at least 5 caused
turnovers so the ratio is not driven by tiny counts.

| Player | Fouls | Games | Per game | Points |
| --- | --- | --- | --- | --- |
| Volpe | 0 | 17 | **0.000** | 30 |
| Parker | 0 | 16 | **0.000** | 11 |
| Britton | 0 | 17 | **0.000** | 10 |
| Peters | 1 | 20 | 0.050 | 14 |
| Guyette | 1 | 20 | 0.050 | 0 |
| Borbi | 1 | 18 | 0.056 | 6 |
| Trinkaus | 2 | 20 | 0.100 | 44 |

13 of 33 players recorded no fouls at all. Team fouls were 164 against
opponents' 131.

**How sensitive it is.** The appearance floor decides the winner outright.

| Floor | Eligible | With zero fouls | Result |
| --- | --- | --- | --- |
| 1+ games | 33 | 13 | thirteen-way tie, unusable |
| 10+ games | 18 | 3 | Volpe, Parker, Britton |
| 15+ games | 18 | 3 | same three |
| 18+ games | 15 | **0** | nobody clean; Peters leads at 0.050 |

Set the bar at 18 games and no eligible player has a clean sheet. Set it at 1
and a third of the roster ties for first. This project uses **10 or more games**,
and among those three Volpe has by far the most involvement, 30 points on 40
shots, so a clean record is the more meaningful.

Changing the measure rather than the floor reorders things again. By disruption
per foul: Guyette 9.00, Maclay 5.00, Peters 5.00, Trinkaus 3.00, Caramelli 2.33.

**What it cannot capture.** Everything the award is actually about. Conduct
toward officials and opponents, foul severity, whether a foul was cynical or
incidental, and anything that never drew a whistle. This metric measures
technical discipline and nothing more, and any answer built on it should say so.

## 3. Strategy

*Prompt 8.* Regenerate with `-q 8`, or `-q 8 --target-wins 3`.

**The problem.** "Should I focus on offense or defense" has no answer until you
say what counts as the defense having done its job in a loss.

**The definition.** A loss is charged to the offense when goals allowed were at
or below the season average allowed of 8.10, and to the defense otherwise. The
cost of flipping a loss is the margin plus one, since a win requires more than a
tie. Possession advantage is measured across all four contested categories.

| Loss | Score | Allowed | Cost to flip |
| --- | --- | --- | --- |
| Navy | 10-11 | 11 | 2 |
| Stanford | 6-8 | 8 | 3 |
| Boston College | 4-7 | 7 | 4 |
| Maryland | 5-9 | 9 | 5 |
| North Carolina | 9-13 | 13 | 5 |
| North Carolina | 9-19 | 19 | 11 |

Flipping the two closest costs **5 goals across a season**, about 0.25 per game.

| Category | Syracuse | Opponents | Share |
| --- | --- | --- | --- |
| Draw controls | 156 | 239 | **39.5%** |
| Ground balls | 356 | 273 | 56.6% |
| Caused turnovers | 237 | 161 | 59.5% |
| Turnovers committed | 271 | 348 | 43.8% |

One category lost out of four, and it is the one that decides who has the ball.

**How sensitive it is.** The cutoff changes the diagnosis.

| Cutoff for "defense held" | Losses charged to the offense |
| --- | --- |
| At or below season mean (8.10) | **2** (Stanford, Boston College) |
| At or below season median (8.0) | **2** (same) |
| Single digits, 9 or fewer | **3** (adds Maryland) |

Maryland conceded exactly 9 and is the swing case. Both models used the
single-digit reading without saying so and reported three; this project uses the
mean and reports two. Neither is wrong, but only one of them was stated.

A better draw rate is worth:

| Target rate | Extra possessions | Per game |
| --- | --- | --- |
| 42% | 9.9 | 0.50 |
| 45% | 21.8 | 1.09 |
| 50% | 41.5 | 2.08 |
| 55% | 61.3 | 3.06 |

Turning possessions into goals needs a conversion rate **the document does not
contain**, so the answer is reported as a grid rather than a number:

| Goals per possession | at 42% | at 45% | at 50% | at 55% |
| --- | --- | --- | --- | --- |
| 0.20 | 2.0 | 4.4 | 8.3 | 12.3 |
| 0.25 | 2.5 | 5.4 | 10.4 | 15.3 |
| 0.30 | 3.0 | 6.5 | 12.4 | 18.4 |
| 0.35 | 3.5 | 7.6 | 14.5 | 21.4 |

Against the 5 goals needed to flip the two closest losses, every assumption in
the grid clears the bar, which is what makes the recommendation robust despite
the missing rate.

**Finishing is not the constraint.** Syracuse converted 0.3733 of its shots
against opponents' 0.3803, while outshooting them 517 to 426. The gap is
possessions, not accuracy.

| Player | Goals | Shots | Rate | vs team | Shots per game |
| --- | --- | --- | --- | --- | --- |
| Muchnick | 25 | 56 | **0.446** | +0.073 | 2.80 |
| Caramelli | 9 | 21 | 0.429 | +0.055 | 1.05 |
| Cotter | 13 | 31 | 0.419 | +0.046 | 1.55 |
| Rich | 17 | 42 | 0.405 | +0.031 | 2.21 |
| Trinkaus | 31 | 80 | 0.388 | +0.014 | 4.00 |
| Guzik | 44 | 118 | 0.373 | -0.000 | 5.90 |

Moving shots between existing players is close to zero-sum: 30 shots reallocated
to the best finisher is worth **+2.19 goals**, 40 shots +2.92. Only additional
possessions raise total volume, which is why the draw circle matters more than
the shooting drill.

**What it cannot capture.** No possession counts, so per-possession efficiency
is an assumption rather than a measurement. No shot location or quality, no
minutes for field players, no opponent strength adjustment, and no record of
which players were on the field for any given goal.

---

# Part 2: Descriptive choices

These are not metrics. They are the conventions that make the factual answers
reproducible and the verdicts in `PROMPT_LOG.md` fair, since several of the
questions have more than one defensible reading.

**Mean or median margin of victory.** Mean 3.93, median 2.0, a gap of 1.93. Four
routs of 8, 9, 10 and 10 goals pull the mean upward while 10 of the 14 wins were
by three goals or fewer. Answers are scored against the **mean**, because that is
what "average" asks for, but the median is the better description of the season
and a model that gives both is doing better than one that gives either.

**Sample or population standard deviation.** Sample throughout. The difference
is small but real: winning margins 3.583 against 3.453, goals per game 3.265
against 3.182. Pandas and Polars both default to sample, which is why the three
scripts from the earlier task agree to nine decimal places. NumPy defaults to
population and would not.

**Who counts as a player.** 33 named players, plus one "Team" row holding 2 draw
controls, 13 turnovers and 20 fouls that belong to no individual. That row is
parsed but excluded from every ranking. It has to be parsed, or the columns stop
reconciling: 144 player fouls plus 20 team fouls equals the 164 the document
states.

**Games played, 20 or 24.** Four independent counts agree on 20: schedule rows,
wins plus losses, the Totals row, and maximum individual games played. The
goalie table states 24 because it counts appearances, 1 plus 20 plus 3, and a
game with two goalies is counted twice.

**Home, away and neutral.** 8 home, 9 away, 3 neutral, inferred from the
opponent string. "at X" is away, "vs X" is neutral, anything else is home. The
document records no tournament or round labels, so any claim about conference
versus postseason games is not supported by it.

**One figure in the document contradicts itself.** Shots on goal by quarter add
to 311 for Syracuse and 248 for opponents, while the team statistics block
reports 363 and 298 for the same quantity. Quarter shooting rates therefore use
total shots rather than shots on goal, and the script prints both so the
discrepancy stays visible.

---

# The pattern

All three qualitative metrics have the same shape. The underlying counts are not
in dispute, and both models read them accurately. What decides each answer is a
threshold: which categories count, how many games qualify a player, what level
of goals allowed counts as a defence doing its job.

Every one of those thresholds is a judgement call, and moving it moves the
answer. That is the finding this project is built around. A defensible answer
states its threshold; both models stated a conclusion instead.
