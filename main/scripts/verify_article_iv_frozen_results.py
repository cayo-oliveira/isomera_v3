#!/usr/bin/env python3
"""Verify Article IV frozen SPEC v2 results using Python's standard library."""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import zipfile
from collections import defaultdict
from pathlib import Path
from statistics import mean


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def average_precision(rows):
    positives = sum(row["label"] for row in rows)
    if not positives:
        raise ValueError("Test result has no positive labels")
    ordered = sorted(rows, key=lambda row: row["score"], reverse=True)
    tp = seen = 0
    terms = []
    for _, group in itertools.groupby(ordered, key=lambda row: row["score"]):
        block = list(group)
        added = sum(row["label"] for row in block)
        seen += len(block)
        tp += added
        terms.append((tp / seen) * (added / positives))
    return math.fsum(terms)


def metrics(rows, threshold):
    tp = fp = fn = tn = 0
    for row in rows:
        actual = row["label"]
        predicted = int(row["score"] >= threshold)
        if actual and predicted:
            tp += 1
        elif not actual and predicted:
            fp += 1
        elif actual:
            fn += 1
        else:
            tn += 1
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "ap": average_precision(rows)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True, help="Extracted test-data ZIP directory")
    parser.add_argument("--require-checkpoints", action="store_true", help="Also require and hash all 640 model weights")
    parser.add_argument("--checkpoint-archives", type=Path, nargs="+", help="Checkpoint ZIPs to validate without extracting them")
    args = parser.parse_args()
    root = args.dataset

    pairs = {}
    with (root / "test_pairs.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = (row["graph_id"], row["node_a"], row["node_b"])
            if key in pairs:
                raise SystemExit(f"duplicate pair row: {key}")
            pairs[key] = int(row["label"])
    if len(pairs) != 599 or sum(pairs.values()) != 135:
        raise SystemExit(f"expected 599 pairs and 135 positives, got {len(pairs)} / {sum(pairs.values())}")

    reference = {}
    with (root / "metrics_by_seed.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            reference[(row["name"], int(row["seed"]))] = row
    if len(reference) != 640:
        raise SystemExit(f"expected 640 per-fit metric rows, got {len(reference)}")

    predictions = defaultdict(list)
    thresholds = {}
    with (root / "frozen_predictions.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            model_id = row["model_id"]
            key = (row["graph_id"], row["node_a"], row["node_b"])
            label, score = int(row["label"]), float(row["score"])
            if key not in pairs or label != pairs[key]:
                raise SystemExit(f"unknown pair or label mismatch: {model_id} {key}")
            threshold = float(row["threshold"])
            if model_id in thresholds and thresholds[model_id] != threshold:
                raise SystemExit(f"inconsistent threshold: {model_id}")
            thresholds[model_id] = threshold
            expected_prediction = int(score >= threshold)
            if int(row["prediction"]) != expected_prediction:
                raise SystemExit(f"thresholded prediction mismatch: {model_id} {key}")
            predictions[model_id].append({"label": label, "score": score})

    if len(predictions) != 640:
        raise SystemExit(f"expected 640 model outputs, got {len(predictions)}")
    per_model = {}
    for model_id, rows in predictions.items():
        if len(rows) != 599:
            raise SystemExit(f"{model_id}: expected 599 rows, got {len(rows)}")
        name, seed = model_id.rsplit("_s", 1)
        ref = reference.get((name, int(seed)))
        if ref is None:
            raise SystemExit(f"no reference metric row for {model_id}")
        observed = metrics(rows, thresholds[model_id])
        for key in ("TP", "FP", "FN", "TN"):
            if observed[key] != int(ref[key]):
                raise SystemExit(f"{model_id}: {key} differs: {observed[key]} != {ref[key]}")
        if abs(observed["ap"] - float(ref["ap"])) > 1e-12:
            raise SystemExit(f"{model_id}: AP differs: {observed['ap']} != {ref['ap']}")
        per_model[model_id] = observed

    headline = {"m01_none": 0.2612, "m63_none": 0.2999, "m00_mesh": 0.8761, "m63_mesh": 0.8788}
    results = {}
    for name, expected in headline.items():
        value = mean(per_model[f"{name}_s{s}"]["ap"] for s in (42, 43, 44, 45, 46))
        if round(value, 4) != expected:
            raise SystemExit(f"headline result mismatch {name}: {value}")
        results[name] = value

    if args.require_checkpoints:
        index = list(csv.DictReader((root / "checkpoint_index.csv").open(encoding="utf-8")))
        if len(index) != 640:
            raise SystemExit("checkpoint index must list exactly 640 models")
        expected = {item["archive_path"]: item["sha256"] for item in index}
        if len(expected) != 640:
            raise SystemExit("checkpoint archive paths are not unique")
        local = all((root / name).is_file() for name in expected)
        if local:
            for name, checksum in expected.items():
                if sha(root / name) != checksum:
                    raise SystemExit(f"hash-mismatched checkpoint: {name}")
        elif args.checkpoint_archives:
            seen = set()
            for archive in args.checkpoint_archives:
                with zipfile.ZipFile(archive) as zf:
                    bad = zf.testzip()
                    if bad:
                        raise SystemExit(f"CRC failure in {archive}: {bad}")
                    for name in zf.namelist():
                        if not name.endswith("/weights.pt"):
                            continue
                        if name not in expected or name in seen:
                            raise SystemExit(f"unknown or duplicate checkpoint in archive: {name}")
                        digest = hashlib.sha256()
                        with zf.open(name) as stream:
                            for block in iter(lambda: stream.read(1024 * 1024), b""):
                                digest.update(block)
                        if digest.hexdigest() != expected[name]:
                            raise SystemExit(f"hash-mismatched checkpoint in archive: {name}")
                        seen.add(name)
            if seen != set(expected):
                raise SystemExit(f"checkpoint archives cover {len(seen)}/640 expected models")
        else:
            raise SystemExit("checkpoint files are not extracted; provide --checkpoint-archives")

    print("PASS: 599 labeled pairs, 640 configurations/seeds, per-fit metrics, and four headline AP means.")
    for name, value in results.items():
        print(f"{name}: AP={value:.10f} (paper display {value:.4f})")
    if args.require_checkpoints:
        print("PASS: all 640 pretrained checkpoint hashes and archive CRCs.")


if __name__ == "__main__":
    main()
