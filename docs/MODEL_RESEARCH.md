# Model research and experiment decision

**December 13, 2026 update:** the new [AgriGuard expansion study](MULTI_SOURCE_TRAINING.md) executes a ResNet18 ImageNet-encoder U-Net and controlled multi-source/augmentation comparisons. See [measured benchmarks](MODEL_BENCHMARKS.md), [field-generalization results](GENERALIZATION_EVALUATION.md), and [deployment decision](MODEL_DEPLOYMENT_DECISION.md). The historical shortlist below predates those experiments; it is not the current execution status.

## Historical shortlist before the expansion

The shipped model remains the small from-scratch RGB U-Net. No new architecture was trained and no new accuracy or independent-field improvement is claimed. Reliability/public demo/GIS work was prioritized over an additional within-field score.

| Candidate | Evidence inspected | Decision |
|---|---|---|
| U-Net + pretrained encoder | [SMP official repository](https://github.com/qubvel-org/segmentation_models.pytorch), documented encoder/weights interface | **Only shortlisted challenger: ResNet18-encoder RGB U-Net.** Minimal decoder/task change, manageable model size; verify encoder-weight terms and compatible normalization before an experiment |
| SegFormer-B0 | [Hugging Face model documentation](https://huggingface.co/docs/transformers/model_doc/segformer) | Credible lightweight transformer option, but new processor/training/checkpoint dependencies without new field labels do not solve the main evidence gap |
| DeepLabV3+ / lightweight variants | [WeedsGalore official baseline code/paper](https://github.com/GFZ/weedsgalore), [Torchvision DeepLabV3 documentation](https://docs.pytorch.org/vision/stable/models/deeplabv3.html) | Dataset authors supply relevant models; their scores and weights are not ours. No download/port or comparative run completed |
| Agricultural pretrained weights | GFZ advertises RGB/MSI, uni/multi-weed checkpoints separately | Not integrated: artifact size, compatibility, license/provenance and reproducible comparison require review. No superiority assumed |
| Domain adaptation | Private audit and [PhenoBench](https://www.phenobench.org/dataset.html) annotation/split documentation | Obtain reviewed labels on independent fields first. Never adapt on predicted masks and call it verified improvement |

SMP core license is MIT; per-file dependencies and pretrained encoder weight rights must still be checked. No SMP/transformer library or externally pretrained weight is needed to run the current app.

## Controlled challenger protocol, if later authorized

Freeze original source scenes, spatial partitions, 3-class mapping, validity masks, physical input scale and full-scene reconstruction. Match RGB inputs across models; apply each encoder's documented normalization without tuning it on test labels. Use seed 42 plus additional seeds when practical, equal training budgets, validation-only checkpoint/threshold selection and separate output directories. Evaluate every valid held-out pixel using identical confusion aggregation; record runtime, parameters and error cases. Preserve original result files.

The current train/validation/test groups are spatial locations inside one field. Each group includes dates used by the other groups: **they are not independent flight, season or field holdouts**. A better score there is only a within-field spatial comparison. Independent labeled Indiana fields are required for a transfer claim; retain an entire test field outside fine-tuning and threshold selection.

Future multispectral work requires verified aligned spectral inputs and per-band units/calibration. Pretrained RGB weights do not automatically accept G/R/RE/NIR or five-band sensor arrays. Calibration and ground truth matter more than adding architectures without a fair evaluation.
