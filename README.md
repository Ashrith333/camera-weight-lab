# Weight Lens

[Open the live scanner](https://ashrith333.github.io/camera-weight-lab/)

Experimental browser-only body-weight estimation for consenting adults, cattle, buffalo, pigs, sheep, goats, horses, dogs, and chickens.

## How to use

**Camera scan**: Select the subject and model, enter a known or approximate standing height, and capture distinct full-body front and side views of a standing subject. Back is optional. Tap Estimate weight. If a photo is cropped, duplicated, or scale is missing, the app will request the missing input instead of giving a generic weight range. The human camera model now uses a compact weight-trained BodyM silhouette regression, fitted on 1,400 subjects and tested on 387 separate subjects. Animal camera geometry remains experimental; no direct weight-trained animal neural network is deployed.

**Measurement models**: Select a compatible model and enter the required physical measurements. No photos are needed. A model fitted on a specific breed or population should only be selected for that population.

| Subject | Available weight model | Inputs |
|---|---|---|
| Adult human | [Lorenz et al. regression](https://scispace.com/pdf/anthropometric-approximation-of-body-weight-in-unresponsive-4lai0cvsvl.pdf) | Height, waist, hip, study sex; checks validated ranges |
| Cattle | [Sahiwal regression](https://www.bioinfopublication.org/include/download.php?id=BIA0003276) | Girth and length; adult female Sahiwal cows |
| Cattle | [Karan Fries regression](https://arccarticles.s3.amazonaws.com/webArticle/articles/ijar1422009.pdf) | Heart girth; adult Karan Fries cows |
| Buffalo | [Murrah regression](https://arccarticles.s3.amazonaws.com/webArticle/articles/ijar1422009.pdf) | Heart girth; adult Murrah buffalo |
| Chicken | [Cobb broiler regression](https://wjbphs.com/sites/default/files/fulltext_pdf/WJBPHS-2020-0087.pdf) | Standing back height or shank circumference; 0–8 week Cobb broilers, Ghana study |
| Cattle, pigs | Standard girth/length equation | Measured heart girth and length |
| Dogs, hens, other animals | Experimental volume proxy | Measured girth and length |

Cattle and buffalo can select their applicable regression in Camera scan as well, but the image-derived input dimensions have **not** been validated against measurements. The studies' R² values describe the published fitted regressions and are not accuracy guarantees or camera-model metrics.

## Vision and privacy

TensorFlow.js DeepLab v3 (Pascal VOC, ADE20K general animal for pigs) detects silhouettes in the browser. The app downloads model assets, but does not upload photos. Camera access requires HTTPS and permission. The site is static and runs on GitHub Pages without a backend.

## Human camera model — trained December 25, 2026

The previous human volume formula significantly overestimated weight. The new default, **BodyM trained Huber regression**, uses 30 height-scaled silhouette features and real scale labels. The model is for noncommercial research (CC BY-NC 4.0); no user images leave the browser. See [training and validation](training/bodym/README.md) and [model artifact](models/human-bodym.json). Test A: 3.99 kg MAE (87 people); Test B: 4.81 kg MAE (300 people) vs 14.30 kg for the approximate old volume baseline. 91.7% of Test B estimates were within 10 kg. These are dataset silhouette metrics, not end-to-end phone-camera validation. No claim of individual accuracy is made.

## Other directly trained camera models evaluated

- [HeightWeightFinder](https://github.com/canaltinigne/HeightWeightFinder) has downloadable PyTorch research checkpoints around 2 GB each; incompatible with the current lightweight static browser setup without conversion and validation.
- [Celeb-FBI weight](https://huggingface.co/arkodeep/celeb-fbi-weight) is a research prototype trained on celebrity photos; its card warns against individual assessment and documents bias. Not integrated.
- [BodyM](https://registry.opendata.aws/bodym/) contains paired silhouettes, actual weight and height; the released human regression is trained on a deterministic subset of this noncommercial research dataset.
- [Beef cattle dual RGB views](https://github.com/ziruoli425-svg/Beef-Cattle-Body-Weight-Estimation-based-on-Dual-View-RGB-Images) uses fixed-channel top and side views; no verified deployable checkpoint matching this capture pipeline.
- [Chicken weight estimation](https://github.com/chingkhei-th/chicken-weight-estimation) requires trained segmentation and a chicken area/weight CSV; not an out-of-the-box smartphone weight regressor.

## Tests and validation

Run `node tests/weight-models.cjs` from repository root. Tests simulate DOM and camera masks, verify published model arithmetic and trained model inference, and confirm single/duplicate-photo, incorrect orientations and missing-scale cases cannot return an invented prediction. No physical-camera/scale accuracy is established. Validate against representative real scale measurements before any pilot. Do not use the output for clinical care, dosing, diet, veterinary treatment, or trading.
