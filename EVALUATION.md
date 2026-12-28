# FormCoach PK evaluation report

## Voice and NLP
- Speech-command / intent accuracy: **1.0** on 18 English and Roman Urdu phrases
- Muscle detection accuracy: **1.0**
- Retrieval hit rate, hybrid: **1.0**
- Retrieval hit rate, keyword baseline: **1.0**
- Plan completeness: **1.0**
- Injury refusal: **True**
- Out-of-scope refusal: **True**
- Chat and voice picked the same chest plan: **True**

## Computer vision
- Trained model: **xgboost**
- Classifier F1: **0.992**
- Rule baseline F1: **1.0**
- Clean squat sample label: `clean`
- Shallow squat rule label: `shallow_squat`

## Coaching loop
- Weak form session changed the next plan: **True**
- Summary example: squat set khatam. Clean reps: 3/8. Form score: 58. Weak point: shallow squat.

## Failure cases and limits
- Roman Urdu spelling varies, so speech-to-text can miss a command even when typed intent works.
- Side view is more reliable than a partial front view.
- Low light and a cropped body reduce pose quality.
- Cue timing is handled in the browser during the faulty rep; the summary is spoken after the set.

## Note
Version 1 stores scores and session summaries, not raw workout video.
