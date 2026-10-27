# Trained model weights go here

This folder is empty on purpose. Drop trained weights in using these
exact filenames — the pipeline code checks for them and activates
automatically once present, no code changes needed:

| Filename | Used by | Trains |
|---|---|---|
| `efficientnetv2.pt` | `pipeline/classification.py` | Disease classification (primary) |
| `swin_transformer.pt` | `pipeline/classification.py` | Disease classification (second opinion / model comparison) |
| `yolo_lesion.pt` | `pipeline/detection.py` | Lesion bounding boxes |
| `mobilenet_severity.pt` | `pipeline/severity.py` | Severity (mild/moderate/severe) |

Grad-CAM (`pipeline/gradcam.py`) doesn't need its own file — it hooks
into `efficientnetv2.pt` once that's present.

Once you drop in a weights file, open the matching module in
`pipeline/` and replace the `raise NotImplementedError` with the
actual model-loading + inference code — the input/output shape is
already defined there.
