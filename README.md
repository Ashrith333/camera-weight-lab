# Weight Lens

[Open the live scanner](https://ashrith333.github.io/camera-weight-lab/)

Experimental browser-only body-weight estimation for consenting adults, cattle, buffalo, pigs, sheep, goats, horses, dogs and chickens (hens/broilers).

## Modes

- **Quick guess:** Capture front and side photos, with optional back view for humans. No inputs required beyond subject type. A stated illustrative height assumption sets the scale; the displayed range is a height sensitivity scenario, not a validated prediction interval.
- **Detailed estimate:** Optional measured height calibrates image scale. Animals can optionally enter actual torso length and chest circumference instead of image geometry. Guided anatomical marking is available for supported non-poultry animals.
- **Poultry:** The Pascal VOC generic bird silhouette is used for chicken photos; torso dimensions are approximated with geometry, not a chicken-trained weight regression model.

## Vision and privacy

TensorFlow.js and DeepLab v3 (Pascal VOC; ADE20K general animal for pigs) run in the browser. The app downloads model assets, but does not upload or store subject images. Camera access requires HTTPS and permission. The app is static and published via GitHub Pages.

## Validation limits

The models estimate silhouettes, not weight directly. Image perspective, clothing, pose, feathers, breed, subject shape and unknown scale can cause substantial error. Known height improves physical calibration but does not guarantee accuracy. Animal tape equations and image geometry must be validated against actual scale measurements on representative subjects. Do not use the estimates for treatment, drug dosing, diagnosis, dietary decisions or commercial weighing.
