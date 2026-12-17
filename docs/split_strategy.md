# Split strategy

The baseline is a **pretrained OCR model used without additional training**, so no training split is needed.

- **Evaluation sample:** 128 of the 510 images (25%), chosen at random with a fixed seed (42) so the same images are used on every run.
- **Other 382 images:** used only to check that the date-parsing rules behave sensibly. The parser is not tuned on the held-out 128.
- **Does it resemble future input?** Only partly. Real input will be phone photos of whole products; these are tight crops of the date text.
- **Limitation:** the split is random per image. If several images come from the same product or label, near-duplicates may sit in both parts and the result may look slightly better than it should. Product identity is not recorded in the annotations, so a group-based split is not possible yet.
