# Measuring tone

## Method

1. **Sample**: up to 25 speeches per party, year and role (government or opposition), 6,385 in total.
   Only speeches of at least 500 characters.
2. **Excerpt**: whole sentences from a random place in the speech, about 60 words. The place is fixed by the
   `excerpt_id`, so a new run scores the same text.
3. **Model**: [german-news-sentiment-bert](https://huggingface.co/mdraw/german-news-sentiment-bert) returns the
   probability of positive, neutral and negative. The version is pinned in `eval/sentiment.py`.
4. **Tone** = positive − negative, from −1 to 1.

## Choice of the model

Three models were compared on 60 excerpts:

| Model | Mean probability | Usable |
|---|---|---|
| german-news-sentiment-bert | 33 % negative, 47 % neutral, 20 % positive | yes |
| german-sentiment-bert (in the milestone plan) | 91 % neutral | no, hardly separates speeches |
| GermEval18 offense | 2 % offensive | no, hardly flags anything |

This only shows that the first model separates speeches, not that it is right.

## Limits

- **Not validated.** The milestone plan asks for 300 passages labelled by hand and a macro F1 of at least 0.70. This is still open.
- The model was trained on social media, reviews and news about migration, not on speeches.
- It rates the topic together with the tone. A calm speech about a war can count as negative.
- Negative is not the same as negative *towards others*, which is what the hypothesis is about.
- One excerpt per speech is enough for averages of a party, not for a single speech, person or month.
- AfD and Linke never governed, so for them party and opposition cannot be separated.

## Results

Follow once all speeches are scored.
