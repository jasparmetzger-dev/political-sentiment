# TODO

What is left from the [milestone plan](docs/meilensteinplan.pdf). State: 28 December 2026.

| Milestone | Week | State |
|---|---|---|
| M1 Research design | 1 | mostly open, nothing is written down on one page |
| M2 Raw data | 3 | almost done, the check of 50 speeches and the election results are missing |
| M3 Panel | 5 | almost done, the switch to quarters has to be confirmed |
| M4 Sentiment validated | 7 | **open, blocks everything after it** |
| M5 Relationship evaluated | 9 | started |
| M6 Draft of the report | 11 | open, `paper/paper.tex` is empty |
| M7 Submission | 12 | open |

## Next steps

1. Label the 300 passages (M4). Without them nobody knows whether the tone scores are right.
2. Write the research design on one page (M1), including the decisions below.
3. Check 50 speeches against the protocols (M2).

## Decisions

- [ ] **Time**: the plan says October 2017 to March 2025, `hypothesis.md` says 1976 to 2026. There are speeches since 1976, but polls only since 1998.
- [ ] **Quarters instead of months**: by the rule in the plan, yes. Polls change by 0.66 points per month, the institutes differ by 0.87.
- [ ] **What is measured**: the hypothesis is about negative language *towards others*, the model only rates how negative a text is.
- [ ] **BSW and members without a group**: currently left out.
- [ ] **Ministers**: currently counted for their party.

## M1 Research design

- [x] Special cases are handled in the parser and described in `docs/data.md`
- [ ] Hypotheses as testable statements, `hypothesis.md` has a first version
- [ ] Unit of analysis and target: party and quarter, mean poll and its change
- [ ] Fix the time span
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
- [x] Chose `german-news-sentiment-bert` instead, not validated
- [ ] **Label 300 passages by hand** as positive, neutral or negative, without seeing the scores
- [ ] Calculate macro F1, at least 0.70 is needed (acceptance criterion)
- [ ] Test Rauh's sentiment dictionary on the same passages
- [ ] Optional: zero-shot classification with a language model
- [ ] If nothing reaches 0.70: train a model on own labels or change the criterion
- [ ] Score with the final method. So far there are only samples, up to 25 speeches per party and quarter

## M5 Relationship evaluated

- [x] Tone in government and opposition: more negative in opposition (`02_sentiment.ipynb`), provisional until M4 is done
- [ ] Finish scoring by quarter and run `03_polls.ipynb` (in progress)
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
