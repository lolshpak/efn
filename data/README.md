# Data

- **Dataset:** Date-Real — 510 cropped images of printed expiry dates on packaged products.
- **Source:** provided by the team as `efn/data/Date-Real`. Original public source and licence: **not yet confirmed**.
- **Annotations:** `annotations.json` maps each image name to its size and a list of boxes
  (`cls` = `year` / `month` / `day`, `bbox`, `transcription`). Some labels have only month+year or month+day.
- **Folder structure expected by the code:**
  ```
  data/Date-Real/
    annotations.json
    images/img_00001.jpg ... img_00510.jpg
  ```
- **Stored in Git:** yes, the set is small (~2 MB). If the licence turns out to forbid redistribution, remove it from
  Git and place it manually in the folder above.
- **Preparation:** none by hand. The pipeline checks that every image listed in `annotations.json` exists, then
  upscales, binarises and OCR-reads each crop.
- **Known gap:** these are already cropped date regions, not full product photos taken in a shop.
