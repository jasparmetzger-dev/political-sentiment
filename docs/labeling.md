# Labeling rules

Every passage gets one label for the tone of the language, as a listener in the Bundestag would hear it.

| Label | The passage mainly |
|---|---|
| `negative` | criticizes, accuses, rejects, mocks, complains or warns |
| `positive` | praises, thanks, welcomes, agrees warmly, shows confidence or presents something as a success |
| `neutral` | describes, explains, asks, argues or demands without a clear judgement, or is evenly mixed |

- **Tone, not topic**: a sober sentence about war or unemployment is neutral.
- It does not matter who or what is criticized.
- The main tone counts. A polite opening before an attack is still negative.
- Irony counts as what is meant.
- A demand is negative only if it blames someone for the current state.
- Only the text is used. Party, year and model scores are hidden while labeling.
- In doubt between two labels: neutral.

## The labels

`labels/passages.csv` has 500 passages of about 60 words, drawn at random from 1998 to 2026 and balanced over parties and years.
180 are negative, 270 neutral and 50 positive.

**Claude (an AI model) read and labeled all of them, once.** They are not labels by a person, see the column `labeled_by`.
An F1 against them shows how well a model agrees with Claude. For the paper, a person should label at least a part again
without looking at the existing labels, and report the agreement.

`uv run python -m political_sentiment.eval.labels` compares the models with the labels (a few minutes without GPU).
