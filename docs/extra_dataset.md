# Extra dataset: Roboflow "expiry-date" (YOLOv8 export)

- **Source:** https://universe.roboflow.com/muhammedalibakaka/expiry-date-kvjw4/dataset/1 , **MIT licence** (per its README).
- **Content:** 209 handheld photos (640x640, mostly grayscale with noise) of packaged products, mostly medicine boxes; a box marks the **date area** on the package.
- **Labels:** 8 classes that name the date *format*, not the text: `exp-`, `mm yyyyy`, `mm-yy`, `mm-yyyy`, `mm.yyyyy`, `per-`, `uav-`, `yyyy-mm`. 363 boxes (321 train, 42 valid), class `mm-yyyy` is 40% of them. There are no transcriptions.
- **Split:** `train` 189 images, `valid` 20, `test` 0. Roboflow augmentation made the 189 train files from only **63 original photos** (about 3 copies each); the 20 valid images are 20 different originals and none overlap with train.
- **What it adds to the project:** Date-Real contains only tight crops. This set contains the missing step: finding the date on a whole package photo. Planned chain: this detector finds the box -> crop -> the Lab 02 OCR reads it.
- **What it does not give:** the true date text, so it cannot score the OCR accuracy, and its small size (63 originals) means any detector trained on it needs careful evaluation on separate photos.
- **Not yet done:** not trained, not part of the service. Not committed to Git (keep the zip locally; licence allows it but it is not needed to run the repo).
