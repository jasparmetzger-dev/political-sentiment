# Measuring tone

## Method

1. **Sample**: up to 25 speeches per party, year and role (government or opposition), 6,385 in total.
   Only speeches of at least 500 characters.
2. **Excerpt**: whole sentences from a random place in the speech, about 60 words. The place is fixed by the
   `excerpt_id`, so a new run scores the same text.
3. **Model**: [german-news-sentiment-bert](https://huggingface.co/mdraw/german-news-sentiment-bert) returns the
   probability of positive, neutral and negative. The version is pinned in `eval/sentiment.py`.
4. **Tone** = positive − negative, from −1 to 1.

For the comparison with polls a second sample is scored the same way: up to 25 speeches per party and quarter since 1998.

## Choice of the model

Three models were compared, first on 60 excerpts and then on 200 (see `02_sentiment.ipynb`):

| Model | Most likely class, 200 excerpts | Usable |
|---|---|---|
| german-news-sentiment-bert | 42 % negative, 42 % neutral, 16 % positive | yes |
| german-sentiment-bert (in the milestone plan) | 86 % neutral | no, hardly separates speeches |
| GermEval18 offense | 0 % offensive | no, hardly flags anything |

This only shows that the first model separates speeches, not that it is right.

## Check against labels

500 passages since 1998 were labeled by the rules in [labeling.md](labeling.md), without looking at the scores.
**The labels are from Claude, not from a person.**

| Model | F1 negative | F1 neutral | F1 positive | Macro F1 |
|---|---|---|---|---|
| german-news-sentiment-bert | 0.67 | 0.67 | 0.42 | **0.59** (95 % interval 0.54 to 0.63) |
| german-sentiment-bert | 0.43 | 0.72 | 0.11 | 0.42 |

- The chosen model is better, but misses the 0.70 of the milestone plan.
- It finds 65 % of the negative passages, and 69 % of what it calls negative is negative.
- It misses much of the negative language of the AfD: 52 % of its passages count as negative, 70 % by the labels.
  For the other parties the two shares are at most 5 points apart.
- The labels also show more negative language in opposition: 51 % of the passages, against 16 % in government.

## Limits

- **Not accurate enough yet.** Macro F1 is 0.59, the milestone plan asks for 0.70. A check by a person is still open.
- The model was trained on social media, reviews and news about migration, not on speeches.
- It rates the topic together with the tone. A calm speech about a war can count as negative.
- It measures how negative the language is, not who or what it is aimed at.
- One excerpt per speech is enough for averages of a party, not for a single speech, person or month.
- AfD and Linke never governed, so for them party and opposition cannot be separated.

## Results

- Parties speak more negatively in opposition. Compared with themselves and with the other parties in the same year, the
  difference since 1998 is −0.16 on the scale from −1 to 1 (95 % interval −0.19 to −0.13). It is about the same since 1976 (−0.14), with only long speeches,
  only the four parties that were in both roles, and only since 2018.
- AfD (−0.33) and Linke (−0.26) are the most negative on average, but they were never in government.

- There is no sign that negative language helps in the polls in opposition. Speaking 0.1 more negatively than usual goes with a change of
  −0.03 points in the next quarter (−0.18 to 0.10), in government 0.21 (−0.02 to 0.46). Only about 19 % of the variation in tone
  by quarter is real, the rest is chance, so an effect could be hidden (`03_polls.ipynb`).
