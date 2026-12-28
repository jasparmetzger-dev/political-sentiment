# TODO

What is left from the [milestone plan](docs/meilensteinplan.pdf). State: 28 December 2026.

| Milestone | Week | State |
|---|---|---|
| M1 Research design | 1 | mostly open, nothing is written down on one page |
| M2 Raw data | 3 | almost done, the check of 50 speeches and the election results are missing |
| M3 Panel | 5 | almost done, the switch to quarters has to be confirmed |
| M4 Sentiment validated | 7 | **open**, the model reaches 0.59 instead of 0.70, and no person has checked the labels |
| M5 Relationship evaluated | 9 | started |
| M6 Draft of the report | 11 | open, `paper/paper.tex` is empty |
| M7 Submission | 12 | open |

## Next steps

1. Label a part of the 500 passages yourself and compare with Claude's labels (M4).
2. Get a better sentiment method, the current one misses the 0.70 (M4).
3. Write the research design on one page (M1), including the decisions below.
4. Check 50 speeches against the protocols (M2).

## Decisions

- [x] **Time**: 1998 to 2026.
- [ ] **Quarters instead of months**: by the rule in the plan, yes. Polls change by 0.66 points per month, the institutes differ by 0.87.
- [x] **What is measured**: negative language in the Bundestag, no matter who it is aimed at.
- [ ] **BSW and members without a group**: currently left out.
- [ ] **Ministers**: currently counted for their party.

## M1 Research design

- [x] Special cases are handled in the parser and described in `docs/data.md`
- [ ] Hypotheses as testable statements, `hypothesis.md` has a first version
- [ ] Unit of analysis and target: party and quarter, mean poll and its change
- [x] Fix the time span: 1998 to 2026
- [ ] Read Proksch et al. 2019 and Rauh 2018
- [ ] Everything on one page

## M2 Raw data

- [x] Protocols, all since 1976 from the DIP API instead of the XML files of two terms
- [x] Speeches with speaker, party and date, without interjections and the chair
- [x] Polls from DAWUM since 2017, and from wahlrecht.de for 1998 to 2016
- [ ] **Check 50 speeches by hand against the protocol** (acceptance criterion)
- [ ] Add the election results of 2017, 2021 and 2025, the poll import skips them
- [ ] Optional: compare with GermaParl2, it could also reveal parsing errors
- [ ] Ask wahlrecht.de before publishing its numbers

## M3 Panel

- [x] Speeches assigned to party and month
- [x] Polls averaged over the institutes, five that cover the whole time
- [x] Speeches counted per party and month, months without a session (`01_exploration.ipynb`)
- [x] Rule for months or quarters calculated (`03_polls.ipynb`)
- [ ] Confirm the switch to quarters

## M4 Sentiment validated

- [x] Tried `german-sentiment-bert`: calls 86 % of the excerpts neutral, not usable
- [x] Chose `german-news-sentiment-bert` instead
- [x] 500 passages labeled by Claude, without seeing the scores (`docs/labeling.md`)
- [ ] **Label a part by hand**: the plan asks for labels by a person
- [x] Calculate macro F1: 0.59 against Claude's labels
- [ ] Reach at least 0.70 (acceptance criterion)
- [ ] Test Rauh's sentiment dictionary on the same passages
- [ ] Optional: zero-shot classification with a language model
- [ ] If nothing reaches 0.70: train a model on own labels or change the criterion
- [ ] Score with the final method. So far there are only samples, up to 25 speeches per party and quarter

## M5 Relationship evaluated

- [x] Tone in government and opposition: more negative in opposition (`02_sentiment.ipynb`), provisional until M4 is done
- [x] Scored by quarter, first result in `03_polls.ipynb`: no sign of an effect in opposition, but the tone is noisy
- [ ] Baseline: explain the poll with the last poll and the role
- [ ] Panel model: change of the poll on tone, with fixed effects per party. A first version is in `03_polls.ipynb`
- [ ] Direction: does tone come before the polls or after? A first version is in `03_polls.ipynb`
- [ ] Robustness: other time unit, a single institute, second sentiment method
- [ ] Answer every hypothesis with effect size and uncertainty, also if there is no effect

## M6 Draft of the report

- [x] README, fixed package versions (`uv.lock`), tests
- [ ] Write methods, results and limits, `docs/data.md` and `docs/sentiment.md` can be used for this
- [ ] State clearly that the relationship is descriptive, tone and polls can influence each other
- [ ] Choose the main figure
- [ ] Let someone else reproduce it with only the repository (acceptance criterion)
- [ ] Get feedback from one person

## M7 Submission

- [ ] Work in the feedback
- [ ] Prepare a presentation, if required
- [ ] Tag the submitted state in the repository
