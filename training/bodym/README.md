# BodyM human regression — noncommercial research

The human camera estimator is fitted on the [BodyM Dataset](https://registry.opendata.aws/bodym/), Amazon Science, published with **Creative Commons Attribution-NonCommercial 4.0** (https://creativecommons.org/licenses/by-nc/4.0/). Do not reuse this trained model commercially without permission. The animal estimators are independent.

Source paper: Nataniel Ruiz, Miriam Bellver, Timo Bolkart, Ambuj Arora, Ming C. Lin, Javier Romero and Raja Bala, *Human Body Measurement Estimation with Adversarial Augmentation*, https://adversarialbodysim.github.io/.

The training script chooses one randomized image pair per subject, extracts the largest connected foreground component, computes longest contiguous body silhouette widths at normalized heights, scales these with actual height and learns the regression target (measured weight in kg). No raw photographs, masks, subject IDs or individual weights are committed. A local feature cache contains research data and must not be pushed.

## Reproduce on CPU

Use Python with numpy, scipy, Pillow, httpx and scikit-learn installed.

```sh
export BODYM_CACHE_DIR=/tmp/weight-lens-bodym
python training/bodym/fetch_features.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python training/bodym/train.py
```

This uses 1,400 disjoint training subjects, 87 Test A subjects, and 300 Test B subjects (one pair per subject). Hyperparameters are selected using five-fold CV on training subjects only. The output is a compact JSON artifact containing learned coefficients and aggregate metrics; the released model is stored in `models/human-bodym.json` and embedded in `index.html`.

## Validation (this release)

| Dataset | Subjects | Trained MAE | Original geometry proxy MAE |
|---|---:|---:|---:|
| Test A (lab) | 87 | 3.99 kg | 16.83 kg |
| Test B (less-controlled) | 300 | 4.81 kg | 14.30 kg |
| Test B, scale weight 55–70 kg | 107 | 3.75 kg | 13.61 kg |

Test B: 91.7% within 10 kg, 90th-percentile absolute error 9.18 kg. The baseline is a 72-row numerical approximation of the original two-view volume estimator. The quality gate accepted 293 of 300 Test B subjects; MAE on accepted test silhouettes was 4.06 kg. It is not a calibrated confidence score. Metrics measure supplied dataset silhouettes, NOT phone RGB-to-mask end-to-end accuracy. The user's actual 63 kg result was not used in fitting.

The app rejects inputs outside the training height bounds or when the front/side torso proportions are inconsistent. It never applies a one-off correction based on the user's reported test. Validate accuracy and subgroup bias on consented scale-paired camera scans before practical use.
