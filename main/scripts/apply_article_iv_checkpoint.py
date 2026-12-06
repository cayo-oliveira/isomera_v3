#!/usr/bin/env python3
"""Apply one released Article IV checkpoint to candidate pairs in a GML graph.

This is an inference utility only: it does not load labels, train, or calibrate.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / "main"
if str(MAIN) not in sys.path:
    sys.path.insert(0, str(MAIN))


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True, type=Path, help="Input graph in GML format")
    parser.add_argument("--pairs", required=True, type=Path, help="CSV with node_a,node_b candidate columns")
    parser.add_argument("--graph-id", help="Select one graph_id when the candidate CSV contains multiple graphs")
    parser.add_argument("--model-id", required=True, help="Checkpoint ID, for example m63_mesh_s42")
    parser.add_argument("--dataset", required=True, type=Path, help="Extracted DataPort test-data directory containing checkpoint_index.csv")
    parser.add_argument("--checkpoint-archives", required=True, nargs="+", type=Path, help="One or more checkpoint ZIP archives")
    parser.add_argument("--output", required=True, type=Path, help="CSV path for scores and thresholded decisions")
    parser.add_argument("--device", choices=("cpu", "mps"), default="cpu")
    return parser.parse_args()


def main() -> None:
    args = arguments()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("Start Python with PYTHONHASHSEED=0 to match the registered graph ordering and ensure repeatable inference.")
    import networkx as nx
    import torch

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)

    from core.algorithms.vmamba_trainable import (
        VMambaTrainableConfig,
        _build_modules_from_config,
        canonical_node_order,
        graph_context_tensor,
        pair_auxiliary_tensor,
    )

    if args.device == "mps" and not (torch.backends.mps.is_built() and torch.backends.mps.is_available()):
        raise SystemExit("MPS was requested but is unavailable; no CPU fallback was used.")
    if args.device == "mps" and os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK", "0").lower() not in {"0", "false", "no"}:
        raise SystemExit("PYTORCH_ENABLE_MPS_FALLBACK is enabled; unset it to require MPS-only inference.")
    device = torch.device(args.device)
    if not args.dataset.is_dir():
        raise SystemExit("--dataset must point to the extracted Article IV test-data directory")

    with (args.dataset / "checkpoint_index.csv").open(newline="", encoding="utf-8") as stream:
        index_rows = list(csv.DictReader(stream))
    matches = [row for row in index_rows if row["model_id"] == args.model_id]
    if len(matches) != 1:
        raise SystemExit(f"Expected one checkpoint-index row for {args.model_id}, found {len(matches)}")
    index = matches[0]
    archive_member = index["archive_path"]
    checkpoint_bytes = None
    for archive_path in args.checkpoint_archives:
        with zipfile.ZipFile(archive_path) as archive:
            try:
                checkpoint_bytes = archive.read(archive_member)
                break
            except KeyError:
                continue
    if checkpoint_bytes is None:
        raise SystemExit(f"Checkpoint {archive_member} was not found in the supplied archives")
    checkpoint_hash = hashlib.sha256(checkpoint_bytes).hexdigest()
    if checkpoint_hash != index["sha256"]:
        raise SystemExit(f"Checkpoint SHA-256 mismatch for {args.model_id}")

    graph = nx.read_gml(args.graph)
    pair_rows: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    with args.pairs.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not {"node_a", "node_b"}.issubset(reader.fieldnames):
            raise SystemExit("Candidate CSV must have node_a and node_b columns")
        if "graph_id" in reader.fieldnames and not args.graph_id:
            raise SystemExit("Candidate CSV has multiple graph contexts; pass --graph-id to select one")
        for row_number, row in enumerate(reader, start=2):
            if "graph_id" in row and args.graph_id and row["graph_id"] != args.graph_id:
                continue
            a, b = str(row["node_a"]), str(row["node_b"])
            if a == b or a not in graph or b not in graph:
                raise SystemExit(f"Invalid/missing graph node in candidate CSV line {row_number}: {a}, {b}")
            pair = tuple(sorted((a, b)))
            if pair in seen:
                raise SystemExit(f"Duplicate candidate pair in CSV: {pair}")
            seen.add(pair)
            pair_rows.append(pair)
    if not pair_rows:
        raise SystemExit("Candidate CSV has no pairs")

    model_id = args.model_id
    try:
        mask = int(index["mask"])
        seed = int(index["seed"])
        threshold = float(index["threshold"])
    except (KeyError, ValueError) as exc:
        raise SystemExit(f"Invalid checkpoint metadata: {exc}")
    use_dap = index["dap"] == "enabled"
    cfg = VMambaTrainableConfig(
        variant="vmamba_mesh_t", scope_layers=("SPEC",), resolution=16,
        channels=("C0", "C1", "C2", "C3", "C4", "C5"),
        architecture="vss_torch", preset="article_cpu", patch_size=2,
        depths=(2, 2, 8, 2), dims=(16, 32, 64, 128),
        hidden_dim=128, embedding_dim=128, mlp_ratio=4.0,
        dropout=0.10, drop_path_rate=0.15, threshold=threshold,
        negative_ratio=16, auxiliary_features=True, seed=seed,
        epochs=20, learning_rate=0.001, weight_decay=0.05,
        optimizer_name="adamw", loss_name="weighted_bce", device=args.device,
    )
    encoder, head = _build_modules_from_config(cfg)
    state = torch.load(io.BytesIO(checkpoint_bytes), map_location="cpu", weights_only=True)
    encoder.load_state_dict(state["encoder"])
    head.load_state_dict(state["head"])
    encoder.to(device).eval()
    head.to(device).eval()

    selected = [f"C{i}" for i in range(6) if mask & (1 << i)]
    channel_mask = torch.tensor([1.0 if f"C{i}" in selected else 0.0 for i in range(6)])[:, None, None]
    nodes = canonical_node_order({node for pair in pair_rows for node in pair})
    embeddings: dict[str, torch.Tensor] = {}
    with torch.no_grad():
        for start in range(0, len(nodes), 64):
            batch_nodes = nodes[start : start + 64]
            tensors = torch.stack([
                graph_context_tensor(graph, node, config=cfg) * channel_mask
                for node in batch_nodes
            ]).to(device)
            batch_embeddings = encoder(tensors)
            embeddings.update({node: embedding for node, embedding in zip(batch_nodes, batch_embeddings)})

        results: list[dict[str, object]] = []
        for start in range(0, len(pair_rows), 256):
            batch_pairs = pair_rows[start : start + 256]
            left = torch.stack([embeddings[a] for a, _ in batch_pairs])
            right = torch.stack([embeddings[b] for _, b in batch_pairs])
            if use_dap:
                dap = torch.stack([
                    pair_auxiliary_tensor(graph, a, b, config=cfg) for a, b in batch_pairs
                ]).to(device)
            else:
                dap = torch.zeros((len(batch_pairs), 16), dtype=torch.float32, device=device)
            scores = torch.sigmoid(head(left, right, dap)).detach().cpu().tolist()
            results.extend({
                "model_id": model_id,
                "node_a": a,
                "node_b": b,
                "score": float(score),
                "threshold": threshold,
                "predicted_duplicate_review_candidate": int(score >= threshold),
                "channels": "+".join(selected) if selected else "none",
                "dap": "enabled" if use_dap else "disabled",
            } for (a, b), score in zip(batch_pairs, scores))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"Wrote {len(results)} scores to {args.output} using {model_id} on {args.device}.")
    print("Predictions are review candidates under this checkpoint's frozen threshold; they are not business adjudications.")


if __name__ == "__main__":
    main()
