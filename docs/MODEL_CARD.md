# Model card — baseline RGB U-Net

**Purpose:** research crop/weed segmentation from UAV imagery, followed by operator review. Not validated for autonomous spraying, dosing, crop-damage decisions or broad farm generalization.

**Meaning of prediction:** classification of vegetation/background already visible in the supplied image. No future weed-emergence, spread or growth forecast is produced.

**Model:** from-scratch three-level U-Net, widths 16/32/64 and bridge 128, GroupNorm, bilinear decoder, 488,739 parameters; RGB channels. Classes background=0, crop/maize=1, merged weed=2. The softmax weed channel is uncalibrated. uint16/65,535 and uint8/255 input scaling; no per-image display stretching enters the model.

**Training:** WeedsGalore, 104 source scenes; 26 validation and 26 held-out test scenes. Official spatial groups keep repeat locations together, but the same field and capture dates occur across splits. This is **not independent acquisition-session or field validation**. Weighted cross entropy + 0.5 weed Dice; AdamW lr 0.001, batch 4, seed 42, 20 epochs, early-stop patience 5; epoch 19 selected by lowest validation loss. Actual original MPS epoch processing total: 269.32 seconds.

**Measured full-test result:** precision **76.33%**, recall **87.58%**, F1 **81.57%**, IoU **68.87%**; 9.36 million valid pixels; fixed threshold 0.5. Confusion counts TN=8,727,703; FP=135,061; FN=61,763; TP=435,473. True weed prevalence 5.31%; predicted positive coverage 6.10%. [Immutable numerical evidence](../results/test/metrics.json), [detailed historical evaluation](EVALUATION.md).

**Weights:** small bundled `samples/model/unet_rgb.pt`, SHA256 `98a30904d5ce0a00cb0acfec768616707ed200604d758c440c2de63301de88cd`. Trusted local checkpoint only; loading uses `weights_only=True`. It is the original trained model, not a newly improved architecture. Own weight licensing remains undecided; training-data attribution is in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

**Known failures:** weak early-stage scenes, small weeds, crop confusion, domain/radiometric/GSD shift, residue and illumination; no multi-seed/field-level uncertainty estimate. RGB orthomosaic accuracy and Indiana transfer are unmeasured. Empty synthetic predictions are retained. Private unlabeled imagery is not used for benchmark computation or training.

**Next evidence:** expert-reviewed labels on independently held-out fields; confirm crop/task classes, fit adaptation only on other training/validation fields, and compare unchanged test inputs/masks/aggregation. No commercial accuracy, savings or PIX4D superiority claim is supported.
