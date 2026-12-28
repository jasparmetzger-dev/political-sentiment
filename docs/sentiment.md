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

## Limits

- **Not validated.** The milestone plan asks for 300 passages labelled by hand and a macro F1 of at least 0.70. This is still open.
- The model was trained on social media, reviews and news about migration, not on speeches.
- It rates the topic together with the tone. A calm speech about a war can count as negative.
- Negative is not the same as negative *towards others*, which is what the hypothesis is about.
- One excerpt per speech is enough for averages of a party, not for a single speech, person or month.
- AfD and Linke never governed, so for them party and opposition cannot be separated.

## Results

- Parties speak more negatively in opposition. Compared with themselves and with the other parties in the same year, the
  difference is −0.14 on the scale from −1 to 1 (95 % interval −0.17 to −0.12). It is about the same with only long speeches,
  only the four parties that were in both roles, and only since 2018.
- AfD (−0.33) and Linke (−0.26) are the most negative on average, but they were never in government.

The comparison with polls is in `03_polls.ipynb`.
