"""Export only the pinned NAVER CLOVA CORD v2 test split for offline evaluation."""

import argparse
import json
from pathlib import Path

DATASET = "naver-clova-ix/cord-v2"
REVISION = "7f0115a4b758a71d6473b8d085751692da2fef98"


def export(rows, destination: Path):
    destination.mkdir(parents=True, exist_ok=False)
    manifest = []
    for index, row in enumerate(rows):
        ground = row["ground_truth"]
        if isinstance(ground, str):
            ground = json.loads(ground)
        if not isinstance(ground.get("gt_parse"), dict):
            raise ValueError(f"Unexpected CORD annotation at row {index}")
        file = f"receipt-{index:03d}.png"
        row["image"].convert("RGB").save(destination / file, format="PNG")
        manifest.append({"image_path": file, "gt_parse": ground["gt_parse"]})
    if len(manifest) != 100:
        raise ValueError(f"Expected 100 rows for the pinned CORD test split, got {len(manifest)}")
    (destination / "source.json").write_text(
        json.dumps(
            {
                "dataset": DATASET,
                "revision": REVISION,
                "split": "test",
                "license": "CC BY 4.0",
                "source": "https://github.com/clovaai/cord",
                "changes": "Images converted to RGB PNG. Only gt_parse annotations retained.",
            },
            indent=2,
        )
    )
    (destination / "test.json").write_text(json.dumps(manifest, ensure_ascii=False))
    print(f"Exported {len(manifest)} receipts to {destination}")


if __name__ == "__main__":
    from datasets import load_dataset

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(
        load_dataset(DATASET, revision=REVISION, split="test", streaming=True, token=False),
        args.destination,
    )
