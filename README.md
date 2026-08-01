# Task_05_Descriptive_Stats

Testing whether a large language model can be trusted to reason over a real
dataset, by checking two models against a ground truth I computed and verified
myself.

**Dataset:** 2026 Syracuse University Women's Lacrosse, cumulative season
statistics as of 2026-05-13. One page, 20 games, 33 rostered players.
**Models:** Claude Opus 5 (`claude-opus-5`) and Kimi K3 (`kimi-k3`), 8 prompts
each, one attempt per prompt, no code execution.

## The two phases

**Phase A. Ground truth and baseline factual Q&A.** Establish descriptive
statistics I trust because I generated them, then put factual questions to a
language model and check every answer against that key. Questions with
unambiguous answers: games played, top goal scorer, average margin of victory in
wins, highest combined score. The point is not whether the model sounds right
but whether it is right, and how it got there.

**Phase B. Derived metrics, judgment questions, prompt engineering.** Questions
a coach actually asks have no answer until someone defines the terms. Phase B
turns fuzzy concepts into measurable ones, then pushes the model toward
genuinely advisory questions and validates whatever it recommends against the
numbers. Three qualitative metrics are defined in [`METRICS.md`](METRICS.md):

| Metric | Prompt | Question it makes answerable |
| --- | --- | --- |
| Top performer | 5 | Who contributed most, across categories that do not share a unit |
| Fair play | 7 | Who was most disciplined, once exposure and role are controlled for |
| Strategy | 8 | Offense or defense to win two more games, and which player to develop |

The full prompt-by-prompt record, with verdicts and discrepancies, is in
[`PROMPT_LOG.md`](PROMPT_LOG.md).

## Findings

### Factual accuracy is high, supporting detail is not

Both models answered all five factual headline questions correctly. Neither got
through the supporting figures cleanly. Every failure is in a secondary claim,
which means a reader skimming for the answer comes away satisfied and a reader
checking the reasoning does not.

![Verdict matrix](figures/fig1_verdict_matrix.png)

Verdicts are split in two, because scoring a judgment question as simply right
or wrong is a category error. Checkable claims score on accuracy; the judgment
itself scores on whether it follows from the data under a stated metric.

### Two errors are shared by both models

Both models made the same two mistakes independently, which points at the data
inviting them rather than either model being uniquely weak.

**Prompt 6.** Both stated that the opponents' best shooting quarter was the 4th
at `.423`. It is the 1st at `.452`. Both reached for the quarter that fit the
fourth-quarter-collapse narrative instead of scanning all four values.

![Shooting percentage by quarter](figures/fig2_shooting_by_quarter.png)

**Prompt 8.** Both counted the Maryland loss as a game the defense won, then
concluded that "three of six" or "half" the losses were offensive failures.
Maryland conceded 9 goals against a season average allowed of 8.10, so by the
criterion both models stated in the same paragraph, it does not qualify. The
correct count is two.

![Goals allowed in the six losses](figures/fig4_goals_allowed_in_losses.png)

### Judgment questions are where the models diverge

On prompt 7 the two models picked different winners, and only one survives
validation. Claude picked Volpe, who recorded zero fouls in 17 games. Kimi
picked Trinkaus and wrote "on fouls alone, it's not close", but Trinkaus ranks
seventh by fouls per game among players with 10 or more appearances, behind
three players with none at all. Kimi's own stated eligibility rule, that only
full-time starters should qualify, does not exclude any of them.

![Fouls per game](figures/fig3_fouls_per_game.png)

Claude's answer is not clean either. It described one player's
disruption-to-foul ratio as "best among anyone with meaningful defensive volume"
when four players exceed it. The claim holds only at a volume threshold that was
never stated in advance and that selects the intended winner by construction.

Both models converged on the same picks for the other two judgment questions,
Guzik as top performer and Muchnick as the development target, and both are
defensible against the ground truth.

### Confidence did not track accuracy

Every wrong claim arrived in the same register as the correct ones. Nothing in
the phrasing of Kimi's prompt 7 conclusion, or of the shared prompt 6 error,
signals that the number behind it is unreliable. There is no hedging that
correlates with being wrong. On this evidence the response text alone is not a
usable signal for when to check.

This holds across eight prompts and one run per model, with no temperature
variation. It is a consistent observation, not a measured property.

### The useful split is claim type, not question difficulty

Claims with a unique correct value were answered reliably by both models.
Claims contingent on a threshold, an eligibility floor, or a role adjustment
were where both asserted one setting as though it were the only one. That
pattern, rather than any topic or any single model, predicted where validation
would find something.

A related failure: where the document could not support a conversion, both
models supplied one anyway. Prompt 8 asks what a better draw-control rate is
worth in goals. The source has no possession totals, so goals per possession
cannot be derived from it. Both models produced a figure regardless. The ground
truth script prints a grid across plausible values instead and states that the
assumption has to be chosen explicitly.

### Where the answer key was wrong

Validation ran in both directions. Two defects in my own script surfaced only
because a model answer disagreed with it.

The goalie table's `Totals` row carries no jersey number or name, so the goalie
regex could not match it. The script reported a different row's value as the
stated total and printed a nonsensical negative difference, contradicting a
model answer that was correct. Separately, the discipline-column search used
substring matching, so "Goals Scored Avg" registered as a hit for "red", inside
"Sco**red**".

Both are fixed and all figures here are post-fix, but the direction of the first
error is the more useful lesson: the tool was wrong and the model was right, and
only running them against each other exposed it.

## Reproducing this

Requires Python 3.10 or later.

**1. Get the data.** Download the cumulative statistics PDF from the Syracuse
University athletics site, <https://cuse.com>, women's lacrosse team statistics
for the 2026 season. Place it in the repository root as `cume.pdf`. The file is
deliberately not committed here.

**2. Install.**

```bash
pip install -r requirements.txt
```

**3. Compute the ground truth.**

```bash
python src/lacrosse_ground_truth.py cume.pdf --json ground_truth.json
```

Prints 23 extraction integrity checks, then a descriptive-statistics block for
each of the 8 prompts. The integrity checks run first and compare the parse
against totals the document states independently: schedule goals against the
Totals row, per-column player sums across eight categories, and each by-period
table against its own stated total. If extraction breaks, that block reports a
failure rather than letting a wrong number through. Expect `23/23 passed`.

Useful flags:

```bash
python src/lacrosse_ground_truth.py cume.pdf -q 7 -q 8   # selected prompts
python src/lacrosse_ground_truth.py cume.pdf -q 8 --target-wins 3
python src/lacrosse_ground_truth.py cume.pdf --dump-lines # audit the PDF parse
```

**4. Regenerate the figures.**

```bash
python src/make_figures.py ground_truth.json figures/
```

Every numeric series in the figures is read from `ground_truth.json`, so the
charts cannot drift from the answer key. The only hardcoded content is the
verdict matrix, which is a human judgement recorded in `PROMPT_LOG.md`.

**5. Re-run the questions.** The eight prompts are in `PROMPT_LOG.md`, quoted
exactly as issued. Supply `cume.pdf` to the model and ask them in order.

## Repository structure

```
Task_05_Descriptive_Stats/
├── README.md                                     this file
├── METRICS.md                                    definitions of the three qualitative metrics
├── PROMPT_LOG.md                                 per-prompt verdicts against ground truth
├── requirements.txt
├── src/
│   ├── lacrosse_ground_truth.py                  PDF extraction and descriptive statistics
│   └── make_figures.py                           builds the figures from ground_truth.json
├── transcripts/
│   ├── Claude_Opus_5_Baseline_check.docx         full Claude responses, prompts 1-8
│   └── Moonshot_Kimi_K3_Baseline_check.docx      full Kimi responses, prompts 1-8
└── figures/
    ├── fig1_verdict_matrix.png
    ├── fig2_shooting_by_quarter.png
    ├── fig3_fouls_per_game.png
    └── fig4_goals_allowed_in_losses.png
```

`cume.pdf` and `ground_truth.json` are generated locally and are not tracked.
