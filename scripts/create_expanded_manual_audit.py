"""Create an expanded manual audit set for AV-proxy following events."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from create_event_audit_plots import event_observations, plot_event


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--observations", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--existing-labels")
    parser.add_argument("--case-type", default="HV-following-AV-proxy")
    parser.add_argument("--lane-type", type=float, default=1)
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--seed", type=int, default=20260618)
    parser.add_argument("--plots-per-sheet", type=int, default=10)
    return parser.parse_args()


def load_font(size: int = 28) -> ImageFont.ImageFont:
    for font_name in ["arial.ttf", "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(font_name, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def select_sample(events: pd.DataFrame, existing_labels: pd.DataFrame | None, n: int, seed: int) -> pd.DataFrame:
    events = events.copy()
    events["event_id"] = events["event_id"].astype(int)
    existing_ids: list[int] = []
    if existing_labels is not None and not existing_labels.empty:
        existing_ids = [int(event_id) for event_id in existing_labels["event_id"].tolist()]

    existing_sample = events[events["event_id"].isin(existing_ids)].copy()
    existing_sample["audit_sample_source"] = "existing_manual_label"
    existing_sample["_order"] = existing_sample["event_id"].map({event_id: i for i, event_id in enumerate(existing_ids)})
    existing_sample = existing_sample.sort_values("_order").drop(columns=["_order"])

    remaining_n = max(n - len(existing_sample), 0)
    remaining = events[~events["event_id"].isin(set(existing_sample["event_id"]))].copy()
    random_sample = remaining.sample(n=min(remaining_n, len(remaining)), random_state=seed).copy()
    random_sample["audit_sample_source"] = "new_random_draw"

    sample = pd.concat([existing_sample, random_sample], ignore_index=True)
    return sample.head(n).copy()


def create_contact_sheets(sample: pd.DataFrame, output_dir: Path, plots_per_sheet: int) -> None:
    plot_paths = [Path(path) for path in sample["audit_plot"].tolist()]
    if not plot_paths:
        return

    font = load_font(24)
    thumb_width = 540
    thumb_height = 400
    label_height = 42
    columns = 2
    rows = math.ceil(plots_per_sheet / columns)

    for page_idx, start in enumerate(range(0, len(plot_paths), plots_per_sheet), start=1):
        page_paths = plot_paths[start : start + plots_per_sheet]
        sheet = Image.new("RGB", (columns * thumb_width, rows * (thumb_height + label_height)), "white")
        draw = ImageDraw.Draw(sheet)
        for offset, plot_path in enumerate(page_paths):
            row = offset // columns
            col = offset % columns
            x = col * thumb_width
            y = row * (thumb_height + label_height)
            event_id = plot_path.stem.replace("event_", "")
            draw.text((x + 12, y + 8), f"event {event_id}", fill="black", font=font)
            with Image.open(plot_path) as image:
                image = image.convert("RGB")
                image.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
                image_x = x + (thumb_width - image.width) // 2
                image_y = y + label_height + (thumb_height - image.height) // 2
                sheet.paste(image, (image_x, image_y))
        sheet.save(output_dir / f"audit_contact_sheet_page_{page_idx:02d}.png")


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    events = pd.read_csv(args.events)
    observations = pd.read_parquet(args.observations)
    existing_labels = pd.read_csv(args.existing_labels) if args.existing_labels else None

    candidates = events[events["case_type"] == args.case_type].copy()
    if "lane_type" in candidates.columns and args.lane_type is not None:
        candidates = candidates[candidates["lane_type"] == args.lane_type]

    sample = select_sample(candidates, existing_labels, args.n, args.seed)
    label_map = {}
    if existing_labels is not None:
        label_map = existing_labels.set_index("event_id").to_dict("index")

    rows = []
    for _, event in sample.iterrows():
        frame = event_observations(observations, event)
        if frame.empty:
            continue
        output = output_dir / f"event_{int(event['event_id']):04d}.png"
        plot_event(frame, event, output)
        row = event.to_dict()
        row["audit_plot"] = str(output)
        previous = label_map.get(int(event["event_id"]), {})
        row["manual_label"] = previous.get("manual_label", "")
        row["manual_decision"] = previous.get("manual_decision", "")
        row["false_positive_flag"] = previous.get("false_positive_flag", "")
        row["label_confidence"] = previous.get("label_confidence", "")
        row["review_note"] = previous.get("review_note", "")
        rows.append(row)

    audit = pd.DataFrame(rows)
    audit.to_csv(output_dir / "expanded_audit_sample_events.csv", index=False, encoding="utf-8-sig")
    audit.to_csv(output_dir / "expanded_manual_label_template.csv", index=False, encoding="utf-8-sig")
    create_contact_sheets(audit, output_dir, args.plots_per_sheet)

    print(f"Saved {len(audit)} expanded audit plots to {output_dir}")
    print(f"Existing labels carried over: {(audit['manual_label'] != '').sum()}")
    print(f"New unlabeled events: {(audit['manual_label'] == '').sum()}")


if __name__ == "__main__":
    main()
