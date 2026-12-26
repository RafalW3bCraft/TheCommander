# Datasets

## Synthetic Indian stress suite
`commander/document_intelligence/synthetic.py` deterministically generates 60 fictional documents (seed `20261221`) with opaque case IDs:

| Category | Documents | Dev | Held-out |
|---|---:|---:|---:|
| Clean supplier bills | 20 | 10 | 10 |
| Blurred and skewed | 10 | 5 | 5 |
| Confusing totals and discounts | 10 | 5 | 5 |
| Missing or unreadable totals | 10 | 5 | 5 |
| Inconsistent amounts | 10 | 5 | 5 |
| **Total** | **60** | **30** | **30** |

Ground truth is kept in the harness, not in image filenames or model inputs. Suppliers, invoice numbers and amounts are fictional.

## CORD v2 public benchmark
- Dataset: https://huggingface.co/datasets/naver-clova-ix/cord-v2
- Verified revision: `7f0115a4b758a71d6473b8d085751692da2fef98`
- License: **CC-BY-4.0**
- Use the test split only; never train on test data; do not redistribute raw CORD images in this repository.
- The loader expects an explicitly exported `test.json` with image paths and `ground_truth`/`gt_parse` containing `total.total_price`.
- CORD contains Indonesian receipts; report its results separately from Indian synthetic bills.

## Input audit on 26 December 2026

The pinned [NAVER CLOVA CORD v2](https://github.com/clovaai/cord) test split was streamed with the dataset loader. The exporter converted images to RGB PNG and retained the gt_parse annotations for private evaluation under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Of 100 receipts, 95 had a total_price label. Zero-based rows 9, 37, 39, 57 and 76 were excluded for missing labels. All 95 eligible images passed image integrity and pixel-budget checks. This is a dataset check only.

The synthetic generator now prints the supplier heading on a dark area and draws the same line total provided to the fixture adapter. Regenerate inputs for comparisons. Older fixture artifacts predate the corrected single-pass cost and image layout.
