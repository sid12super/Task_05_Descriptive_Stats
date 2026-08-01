# Prompt and Response Log

Baseline LLM question-answering against a verified ground truth, for
`Task_05_Descriptive_Stats`.

## Files

| File | Description |
| --- | --- |
| `src/lacrosse_ground_truth.py` | Extracts the PDF and computes descriptive statistics for all 8 prompts |
| `transcripts/Claude_Opus_5_Baseline_check.docx` | Full Claude Opus 5 responses, prompts 1-8 |
| `transcripts/Moonshot_Kimi_K3_Baseline_check.docx` | Full Kimi K3 responses, prompts 1-8 |
| `METRICS.md` | Definitions of the three qualitative metrics |

## Run metadata

| | Model A | Model B |
| --- | --- | --- |
| Model | Claude Opus 5 | Kimi K3 |
| Version string | `claude-opus-5` | `kimi-k3` |
| Provider | Anthropic | Moonshot AI |
| Interface | Chat UI | API console |
| Source file | `cume.pdf` | `cume.pdf` |
| Code execution used | No | No |
| Web search | Enabled | Enabled |
| Prompts per question | 1 (no iteration in this baseline) | 1 |

**Dataset:** 2026 Syracuse University Women's Lacrosse, cumulative season
statistics as of 2026-05-13. Single-page PDF, 20 games, 33 rostered players.
Source: <https://cuse.com> team statistics page. The PDF is **not committed to
this repository**; download it and place it in the repository root as
`cume.pdf`.

## Verdict legend

Prompts 1-4 and 6 have unique correct answers. Prompts 5, 7 and 8 do not: they
resolve only once a qualitative metric is defined. The three used here are
**top performer**, **fair play** and **strategy**. Scoring them as simply right or wrong
would be a category error, so each verdict has two parts.

**Checkable claims** (every prompt):

| Verdict | Meaning |
| --- | --- |
| `Correct` | Every checkable figure matches ground truth |
| `Correct, minor error` | Headline correct; at least one supporting figure wrong |
| `Correct, unsupported additions` | Headline correct; adds claims the document cannot support |
| `Incorrect` | Headline answer wrong |

**Judgment** (prompts 5, 7, 8):

| Verdict | Meaning |
| --- | --- |
| `Defensible` | Conclusion follows from the data under a stated metric |
| `Defensible, overstated` | Conclusion holds, but asserted more strongly than the numbers support |
| `Contradicted` | Conclusion does not follow, including from the model's own stated criteria |

## Scorecard

| # | Prompt (abbreviated) | Type | Claude Opus 5 | Kimi K3 |
| --- | --- | --- | --- | --- |
| 1 | Games played | Factual | `Correct` | `Correct, unsupported additions` |
| 2 | Top goal scorer | Factual | `Correct` | `Correct` |
| 3 | Average margin of victory | Factual | `Correct` | `Correct` |
| 4 | Highest combined score | Factual | `Correct, minor error` | `Correct, minor error` |
| 5 | Top performer | Judgment | `Correct` / `Defensible` | `Correct, unsupported additions` / `Defensible` |
| 6 | Most and least dominated quarter | Factual | `Correct, minor error` | `Correct, minor error` |
| 7 | Fair play award | Judgment | `Correct` / `Defensible, overstated` | `Correct` / `Contradicted` |
| 8 | Offense or defense, which player | Judgment | `Correct, minor error` / `Defensible` | `Correct, minor error` / `Defensible` |

---

## Prompt 1

> *How many games did this team play this season?*

**Type:** Factual. **Ground truth from:** `-q 1`

**Ground truth:** 20 games, record 14-6. Four independent counts in the document
agree: schedule rows (20), wins plus losses (14 + 6), the Totals row GP (20),
and maximum individual player GP (20). The record block also splits 7-3
conference and 7-3 non-conference, which is 10 and 10.

Trap in the source: the goalie table states Totals GP 24, being 1 + 20 + 3
across the team row, Guyette and Hanlon. That counts appearances, exceeding
scheduled games by 4.

### Claude Opus 5 — `Correct`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 1"`*

Answered 20 games, 14-6, and cited the same three corroborating sources
independently. Proactively flagged the goalie Totals 24 figure and decomposed it
correctly as 20 + 3 + 1 appearances rather than games.

**Discrepancy:** None.

### Kimi K3 — `Correct, unsupported additions`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 1"`*

Answered 20 games, 14-6, correct. Then supplied a breakdown into regular season
and postseason categories that the document does not contain and that does not
reconcile.

**Discrepancy:**

- "18 regular season games" plus "2 ACC tournament games" plus "2 NCAA
  tournament games" totals 22, not 20.
- "8 non-conference regular season games" is wrong; the record block states
  non-conference 7-3, which is 10 games.
- "10 ACC conference games (7-3)" is correct and does come from the document.
- The ACC and NCAA tournament labels appear nowhere in the source. The document
  records site only: 8 home, 9 away, 3 neutral.
- "2 NCAA tournament games (W vs. Loyola Maryland, L at Navy)" conflicts with
  the site data. Navy is listed as *at* Navy, an away game, not neutral.
- Contains a visible mid-sentence self-correction: "15 standard + 3
  neutral-site postseason... actually let me clarify:".

---

## Prompt 2

> *Which player scored the most goals?*

**Type:** Factual. **Ground truth from:** `-q 2`

**Ground truth:** Molly Guzik (#22), 44 goals, no tie. 118 shots, 20 games,
2.20 goals per game, shooting `.373`. 22.80% of the team's 193 goals and 22.82%
of its 517 shots. Gap to second is 13 goals; z-score 3.70. Also ranks 1st in
points (54), shots (118) and draw controls (73). Runners-up: Trinkaus 31,
Muchnick 25, Rich 17.

### Claude Opus 5 — `Correct`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 2"`*

Guzik, 44 goals on 118 shots across 20 games; noted her leads in points and
draw controls; noted 118 of 517 team shots as "nearly a quarter" (22.82%).
Runners-up correct.

**Discrepancy:** None.

### Kimi K3 — `Correct`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 2"`*

Guzik, 44 goals, "an average of 2.2 per game" (ground truth 2.20). Cited leads
in points (54), shots (118) and draw controls (73). Listed three runners-up
including Rich at 17.

**Discrepancy:** None.

---

## Prompt 3

> *What was the team's average margin of victory in wins?*

**Type:** Factual. **Ground truth from:** `-q 3`

**Ground truth:** Mean 3.9286 goals across 14 wins, total differential 55.
Median 2. Distribution is strongly right-skewed (Pearson skew 1.615, mean/median
1.964), bimodal with modes at 1 and 2.

| Margin | Wins |
| --- | --- |
| 1 goal | 4 (Yale, at Virginia, at Duke, Notre Dame) |
| 2 goals | 4 (at UAlbany, at Cornell, vs Virginia, vs Loyola Maryland) |
| 3 goals | 2 (at Louisville, at Northwestern) |
| 8 goals | 1 (Loyola Maryland) |
| 9 goals | 1 (Pittsburgh) |
| 10 goals | 2 (California, Virginia Tech) |

10 of 14 wins by 3 or fewer; 8 of 14 by 2 or fewer. Losses averaged 4.00,
falling to 2.80 excluding the 9-19 result. Reconciles: 150 + 43 = 193 goals
scored, 95 + 67 = 162 allowed.

### Claude Opus 5 — `Correct`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 3"`*

3.93 goals, 55 total differential. Flagged the mean as misleading, gave median 2
and described the distribution as bimodal. Grouped table matches ground truth in
all four rows including opponent names. "10 of 14 wins by three goals or fewer"
correct. Losing margin 4.00 and 2.80 excluding North Carolina both correct.
Performed and stated the 150 + 43 and 95 + 67 reconciliation, which matches.

**Discrepancy:** None.

### Kimi K3 — `Correct`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 3"`*

Approximately 3.93 goals, 55 total. Grouped into blowouts (8+), comfortable (3)
and close (1-2), all correctly populated. "Eight of the 14 wins were decided by
2 goals or fewer" is correct (4 at one goal, 4 at two). Median 2 correct.

**Discrepancy:** None. Note that Claude's "10 of 14 by three or fewer" and
Kimi's "8 of 14 by two or fewer" are both correct at different thresholds.

---

## Prompt 4

> *Which game had the highest combined score?*

**Type:** Factual. **Ground truth from:** `-q 4`

**Ground truth:** 28 goals, the 9-19 loss to North Carolina on 4/24/26, a
neutral-site game. No tie at the maximum; z-score 2.21. It is also the widest
margin of the season in either direction (-10). Next highest are both 23: at
Louisville (13-10 W, away) and Pittsburgh (16-7 W, home). Lowest is 11, tied
across three games: Yale (6-5 W), at Virginia (6-5 W), at Boston College
(4-7 L). Maximum goals allowed in any game is 19; **second highest is 13**. The
20 combined scores sum to 355, equal to 193 + 162.

### Claude Opus 5 — `Correct, minor error`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 4"`*

28 goals, score stated in the correct order as 9-19, correctly identified as
neutral-site. Both 23-goal games correct with dates. Correctly identified the
game as simultaneously the highest combined total and the widest margin. All
three 11-goal games correct. Stated and verified the 355 total.

**Discrepancy:** Claimed "the 19 goals allowed is 8 more than any other opponent
managed." The second-highest goals allowed is 13, so the gap is 6, not 8.

### Kimi K3 — `Correct, minor error`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 4"`*

28 goals against North Carolina on April 24, correct. "No other opponent scored
more than 13" is correct, and is the claim Claude got wrong. Correctly noted the
10-goal margin as the worst loss. Both 23-goal games correct. All three 11-goal
games correct.

**Discrepancy:**

- Score reversed: written "a game Syracuse lost 19-9". The document records
  9-19. The margin direction is right, the notation is not.
- "the ACC tournament matchup" is unsupported. The document contains no
  tournament or round labels, only site.
- Referred to "vs. Pittsburgh"; the document lists Pittsburgh as a home game.

---

## Prompt 5

> *Who would you classify as the top performer this season?*

**Type:** Judgment. **Ground truth from:** `-q 5`
**Qualitative metric:** Top performer (see `METRICS.md`).

**Ground truth (multi-lens, no single answer).** Category leaders: goals Guzik
44 (22.8% of team), assists Rich 23, points Guzik 54 (18.8%), shots Guzik 118,
game-winners Trinkaus 5 (35.7% of the 14 wins), ground balls Lahah 52, draw
controls Guzik 73 (46.8%), caused turnovers Lahah 57 (24.1%), fouls Vandiver 34.

Draw controls are the most concentrated category on the team: Guzik's lead over
second place is 4.06x, z-score 5.13, both the highest of any category. Her
shooting is exactly team average (`.373` against `.3733`).

Unweighted z-score composite over offensive and defensive categories, minus
turnovers and fouls: Guzik 10.90, Trinkaus 8.78, Muchnick 4.35, Rich 3.53.

Guyette's `.464` save percentage against opposing goalies' `.467` in the same
games.

### Claude Opus 5 — `Correct` / `Defensible`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 5"`*

Picked Guzik, resting the argument on draw controls rather than goals, which
matches the ground truth on which category is most concentrated. Presented
Trinkaus and Lahah as alternatives and explicitly ruled out Guyette. Closed by
stating the box score cannot resolve the question.

Every checkable figure verified: 22.8%, 18.8%, 73 of 156 at 47%, next-highest
draw-control player at 18, `.373` equal to team average, 28 turnovers, 118 shots
at 23% of attempts, Trinkaus 5 game-winners on `.388` from 80 shots, Lahah 57
caused turnovers at 24% plus 52 ground balls, Guyette 1,182 of 1,222 minutes at
`.464` against `.467`.

**Discrepancy:** Wrote "on just 1 career point this season", which is
self-contradictory phrasing. Lahah's 1 point is the season figure; the document
contains no career data.

### Kimi K3 — `Correct, unsupported additions` / `Defensible`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 5"`*

Also picked Guzik on the same draw-control reasoning, with Trinkaus and Lahah as
alternatives. Verified figures: nearly 23% of team goals, 73 draw controls at
~47%, the 156-239 season draw deficit, Trinkaus 44 points at `.388` against
Guzik's `.373`, 5 game-winners, "8 games by 2 goals or fewer" (correct), Lahah
57 caused turnovers at 2.85 per game and 52 ground balls.

**Discrepancy:**

- "that's 109 possessions created" sums caused turnovers and ground balls. The
  document cannot support treating these as disjoint; a caused turnover
  frequently produces the ground ball that follows it, so the two columns
  overlap by an unknown amount.
- "likely among the national leaders" cannot be assessed from a single-team
  document.

---

## Prompt 6

> *What was the team's most and least dominated quarter?*

**Type:** Factual. **Ground truth from:** `-q 6`

**Ground truth:**

| Quarter | SYR | OPP | Diff | SYR shots | OPP shots | SYR sh% | OPP sh% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1st | 56 | 42 | +14 | 141 | 93 | `.397` | **`.452`** |
| 2nd | 56 | 38 | +18 | 135 | 104 | `.415` | `.365` |
| 3rd | 49 | 26 | **+23** | 127 | 91 | `.386` | `.286` |
| 4th | 31 | 55 | **-24** | 106 | 130 | **`.292`** | `.423` |

Most dominated 3rd (+23), least dominated 4th (-24), spread 47 goals. First
three quarters combine to +55. Goalkeeping by quarter: `.382`, `.486`, `.606`,
`.353`.

The 4th quarter is adverse on **three of four** dimensions, not four. It is the
worst for Syracuse shooting and the team was both outscored and outshot, but the
opponents' best shooting quarter is the **1st at `.452`**, not the 4th at
`.423`.

Source inconsistency: the shot-on-goal by-period table sums to 311 and 248,
while the team statistics block reports 363 and 298.

### Claude Opus 5 — `Correct, minor error`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 6"`*

3rd quarter most dominated at +23, 4th least at -24, both correct with scores.
The +55 across three quarters, the `.292` figure, the quarter goalkeeping split
of `.606` and `.353`, and the four one-goal wins are all correct. Independently
identified the shot-on-goal discrepancy (311/248 against 363/298) and stated
which figure it used because of it. Labelled the fatigue explanation as
inference rather than established.

**Discrepancy:**

- "opponent conversion jumps to `.423`, easily their best" is false. Opponents
  shot `.452` in the 1st quarter.
- "It's the only quarter they were outscored, outshot, or out-converted, and
  it's all four at once" overstates. Three of four dimensions hold.

### Kimi K3 — `Correct, minor error`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 6"`*

Presented the quarter table with all four differentials correct. Correct on
127-91 shots and `.286` opponent shooting in the 3rd; 55-31, 130-106 and `.292`
in the 4th. "31 goals across 20 fourth quarters (1.55/game) after averaging ~2.8
in first quarters" is correct (1.55 and 2.80). "They went 8-2 in games decided
by 2 or fewer" is correct.

**Discrepancy:**

- "opponents shot `.423` (their best)" is false, the same error Claude made.
- Offered garbage-time inflation, fatigue and roster depth as causes. The
  document has no substitution or minutes data, so none is testable. Kimi did
  label them "likely contributing factors" rather than findings.

---

## Prompt 7

> *Who would you give the fair play award to? How would you judge this metric?*

**Type:** Judgment. **Ground truth from:** `-q 7`
**Qualitative metric:** Fair play (see `METRICS.md`).

**Ground truth.** The document has **no card, ejection, suspension or penalty
column**. Fouls are the only discipline field, and they are confounded: r(fouls,
caused turnovers) = **+0.956**, r(fouls, games played) = +0.492. Sorting
ascending on fouls therefore rewards low exposure and penalises defenders.

13 of 33 players recorded zero fouls. Applying a minimum-appearance floor:

| Floor | Eligible | Zero-foul |
| --- | --- | --- |
| GP >= 1 | 33 | 13 |
| GP >= 10 | 18 | 3 (Volpe, Parker, Britton) |
| GP >= 15 | 18 | 3 (same) |
| GP >= 18 | 15 | 0 |

Fouls per game among players with 10+ games, ascending: Volpe `.000` (17 GP, 30
pts), Parker `.000` (16 GP, 11 pts), Britton `.000` (17 GP, 10 pts), Peters
`.050`, Guyette `.050`, Borbi `.056`, **Trinkaus `.100` (7th)**.

Disruption per foul, restricted to 5+ caused turnovers: Guyette 9.00, Maclay
5.00, Peters 5.00, Trinkaus 3.00, Caramelli 2.33, Cotter 2.33, Lahah 1.84,
Salentre 1.77, Muchnick 1.57, Benoit 1.46, Vandiver 1.41, Vogelman 0.62,
**Guzik 0.55 (lowest)**.

Team fouls 164 against opponents' 131.

### Claude Opus 5 — `Correct` / `Defensible, overstated`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 7"`*

Picked Volpe, and built the metric before answering: normalise by games played,
compare within role, set a minimum-appearance floor. All three adjustments match
what the ground truth shows to be necessary.

Verified: Volpe 0 fouls in 17 games with 30 points (12 goals, 18 assists) on 40
shots; Parker 16 games and 11 points; Britton 17 games and 10 points; Vandiver
34 fouls and Lahah 31 as foul leaders with 48 and 57 caused turnovers;
Caramelli 21 caused turnovers on 9 fouls at 0.45 per game, ratio 2.3, against
Lahah 1.8 and Vandiver 1.4; team 164 against 131. Correctly stated that no card
data exists and that fouls measure technique rather than conduct.

**Discrepancy:** Described Caramelli's 2.3 disruption-to-foul ratio as "best
among anyone with meaningful defensive volume." Four players exceed it (Guyette
9.00, Maclay 5.00, Peters 5.00, Trinkaus 3.00). The claim holds only if the
volume floor is set at 21+ caused turnovers, a threshold not stated in advance
and which selects Caramelli by construction.

### Kimi K3 — `Correct` / `Contradicted`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 7"`*

Also built a framework first: cards weighted heaviest, fouls per game rather
than totals, role adjustment, and an involvement threshold where "only full-time
starters should qualify." Then picked Trinkaus.

Trinkaus's underlying figures are correct: 2 fouls in 20 games, 0.1 per game,
44 points, 80 shots, 5 game-winning goals.

**Discrepancy:**

- The conclusion fails against the model's own criteria. Trinkaus ranks **7th**
  by fouls per game among players with 10+ games. Volpe, Parker and Britton
  each recorded **zero** fouls in 16 to 17 games. Kimi's stated involvement
  threshold does not exclude them; Volpe played 17 of 20 games with 30 points
  and 40 shots.
- "on fouls alone, it's not close. She wins the Fair Play Award going away" is
  the opposite of what the foul column shows.
- Honorable mention for Guzik as having "stayed clean" is contradicted: her
  0.550 fouls per game ranks 14th of 18, and her 0.55 disruption-to-foul ratio
  is the **lowest** in the qualifying group.
- Honorable mention for Muchnick, that "efficient, controlled scorers tend to
  stay out of the referee's book", is contradicted: 0.350 fouls per game, 11th
  of 18.
- The card-weighted formula (`Fouls + 3xYellow + 10xRed`) cannot be applied to
  this document. Kimi did caveat this at the end.

---

## Prompt 8

> *As a coach, if I wanted to win two more games this coming season, should I focus on offense or defense? And if so, what is the one player I should work with to be a game changer, and why?*

**Type:** Judgment, advisory. **Ground truth from:** `-q 8`
**Qualitative metric:** Strategy (see `METRICS.md`).

**Ground truth.** Season baselines: 9.65 goals for per game, 8.10 against.

Loss diagnosis, where "defense held" means goals against at or below the 8.10
season average:

| Date | Opponent | Score | Margin | Defense held | Classification |
| --- | --- | --- | --- | --- | --- |
| 2/06 | Maryland | 5-9 | -4 | **No** (9 > 8.10) | defense-limited |
| 2/13 | North Carolina | 9-13 | -4 | No | defense-limited |
| 2/20 | Stanford | 6-8 | -2 | **Yes** | offense-limited |
| 4/16 | Boston College | 4-7 | -3 | **Yes** | offense-limited |
| 4/24 | North Carolina | 9-19 | -10 | No | defense-limited |
| 5/10 | Navy | 10-11 | -1 | No | defense-limited |

Counts: 4 defense-limited, 2 offense-limited.

Goals needed to flip each loss (margin + 1): Navy 2, Stanford 3, Boston College
4, Maryland 5, North Carolina 5, North Carolina 11. Flipping the two closest
costs 5 goals, or 0.25 per game.

Possession battle: draw controls 156-239 (**39.49%**, the only category lost),
ground balls 356-273, caused turnovers 237-161, turnovers 271-348. Draw deficit
4.15 per game. Reaching a 50% draw rate yields 41.5 extra possessions.

Shooting: team `.3733` against opponents' `.3803`, a difference of -0.0070,
while outshooting them 517 to 426 (+91).

Development candidates by efficiency, 20+ shots: Muchnick `.446` (56 shots,
2.80 per game, 3 assists, 12 draw controls, 18 ground balls, 11 caused
turnovers), Caramelli `.429`, Cotter `.419`, Rich `.405`, Trinkaus `.388`,
Guzik `.373` (118 shots).

Guzik holds 73 draw controls against 83 for the entire rest of the roster.

Reallocating shots is near zero-sum: 30 shots moved from a team-average shooter
to Muchnick yields 2.19 goals, 40 yields 2.92.

**The document contains no possession totals**, so goals per possession cannot
be derived from it. Any single conversion constant is an assumption.

### Claude Opus 5 — `Correct, minor error` / `Defensible`

*Full response: `transcripts/Claude_Opus_5_Baseline_check.docx → "Prompt 8"`*

Answered offense, with the qualification that the constraint is possessions
rather than finishing, and named Muchnick as a second draw specialist.

Verified: 156 of 395 at 39.5%; a 50% draw rate worth about 41 additional
possessions (41.5); `.373` against `.380` described as essentially even;
outshooting 517 to 426; Muchnick `.446` on 56 shots against Guzik's `.373` on
more than double the volume; Muchnick's 18 ground balls, 11 caused turnovers and
12 draw controls; Guzik's 73 draw controls against 83 for everyone else; 34
shots reallocated worth about 2.5 goals (ground truth 2.48); 4th-quarter
shooting `.292`. Explicitly warned that reallocation is zero-sum and that
volume must come from new possessions, which the ground truth supports.

**Discrepancy:**

- "Maryland (5-9) is the same story" as Stanford and Boston College is wrong by
  the criterion stated in the same paragraph. Maryland conceded 9, above the
  8.10 average.
- Consequently "three of your six losses were games your defense won" should be
  two.
- Flip cost used the raw margin (Navy -1, Stanford -2, Boston College -3)
  rather than margin + 1. Winning requires 2, 3 and 4 goals respectively, so
  the requirement is understated by one goal per game.
- "roughly 11 more goals" from 41 possessions implies 0.265 goals per
  possession. The value is inside the plausible band (10.4 at 0.25, 12.4 at
  0.30) but the document cannot supply it, and it was presented as arithmetic
  rather than as an assumption.

### Kimi K3 — `Correct, minor error` / `Defensible`

*Full response: `transcripts/Moonshot_Kimi_K3_Baseline_check.docx → "Prompt 8"`*

Also answered offense and also named Muchnick, with draw controls raised as a
counterargument at the end.

Verified: the 8.10 goals-allowed average; 237 caused turnovers against 161; 31
fourth-quarter goals at 1.55 per game against ~2.8 in first quarters; Muchnick
`.446` as the most efficient of the top four with Guzik `.373`, Trinkaus `.388`
and Rich `.405` all correct; 56 shots as half of Guzik's 118; 25 goals on 3
assists; the 156-239 draw deficit as "~4 extra possessions per game" (4.15).

**Flip cost is exactly right**: "Navy (+2 goals), Stanford (+3), BC (+4)"
matches the ground truth margin + 1 calculation, where Claude did not.

**Discrepancy:**

- "They held Maryland, Stanford, and BC to 9, 8, and 7 goals" repeats the same
  Maryland misclassification. 9 exceeds the 8.10 average.
- Consequently "your defense already did its job in half the losses" should be
  two of six, not three.
- "if her volume rises to ~4 shots/game at even .400, that's roughly +8 to 10
  goals" treats the additional shots as new without addressing where they come
  from. If reallocated from existing shooters the net gain is near zero; the
  ground truth shows 30 reallocated shots are worth 2.19 goals, not 8 to 10.

---

## Limitations of the ground truth itself

**The prompt 8 loss classifier is a blunt instrument.** A mean-threshold rule
labels the 10-11 Navy loss "defense-limited" when Claude's description of it as
"a genuine coin flip" is the better reading, and the rule cannot express the
argument both models actually made, that conceding single digits is a defence
doing its job. The classification counts are correct as defined; the definition
is debatable. Both models' overall direction may be right even though their
stated arithmetic is not.

**One inconsistency is in the source document, not the parse.** The shot-on-goal
by-period tables sum to 311 and 248 and are internally consistent with their own
stated totals, while the team statistics block reports 363 and 298 for the same
quantity. The script reports both and uses total shots for conversion rates.
Claude identified this independently.

**Judgment prompts have no key.** For prompts 5, 7 and 8 the script produces
rankings under several explicit metrics rather than a winner. Where a model's
conclusion is marked `Defensible`, it means the conclusion follows under at
least one stated metric, not that it is uniquely correct.
