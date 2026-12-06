# Article IV in Isomera v3: files, reproduction, and model use

This release offers two distinct workflows. The first reproduces the exact reported metrics from the frozen test predictions. The second loads one of the released trained models and applies it to candidate pairs in a graph. Neither workflow trains a model.

## Where everything lives

### Source code

Repository: <https://github.com/cayo-oliveira/isomera_v3>

Relevant files in the repository:

| Path in Isomera v3 | Purpose |
|---|---|
| `main/scripts/verify_article_iv_frozen_results.py` | Recalculates the paper's exact metrics from frozen scores and validates the model archive hashes. |
| `main/scripts/apply_article_iv_checkpoint.py` | Loads one pretrained model and scores candidate node pairs from a GML graph. |
| `main/core/algorithms/vmamba_trainable.py` | Builds the graph-context channels, the 16-value DAP vector, and the neural encoder used by inference. |
| `main/core/algorithms/vmamba_mesh.py` | Defines canonical graph ordering, contexts, and pair features used to calculate DAP. |
| `main/docs/ARTICLE_IV_REPRODUCTION.md` | This guide. |

### Dataset and model files

The IEEE DataPort Standard Dataset record contains four ZIP files plus `Isomera_SPECv2_SHA256SUMS.txt`:

| Download | Contents |
|---|---|
| `Isomera_SPECv2_HeldOut_TestData_and_FrozenScores.zip` | Five held-out GML graphs; the complete 599-pair labeled test universe; frozen scores for every fit; per-fit and headline metrics; checkpoint index; README and data dictionary. |
| `Isomera_SPECv2_PretrainedCheckpoints_001.zip` | 214 ready-to-use checkpoint weight files. |
| `Isomera_SPECv2_PretrainedCheckpoints_002.zip` | 214 ready-to-use checkpoint weight files. |
| `Isomera_SPECv2_PretrainedCheckpoints_003.zip` | 212 ready-to-use checkpoint weight files. |
| `Isomera_SPECv2_SHA256SUMS.txt` | SHA-256 for the four ZIPs, allowing checks after download. |

Each checkpoint is a final trained model's encoder and pair-head weights. Its model ID, channel mask, DAP setting, seed, threshold, archive member, and weight hash are in `checkpoint_index.csv` inside the test-data ZIP. For example, `m63_mesh_s42` means all six channels, DAP enabled, seed 42. No training, development, or calibration rows are distributed.

The files are ready for the author to upload. The actual DOI link will be added to the repository after IEEE DataPort creates the record. Until then, the DataPort download link is pending; do not substitute a guessed DOI.

## Step 1: download and unpack the test data

Download the four ZIPs and `Isomera_SPECv2_SHA256SUMS.txt` from the linked DataPort record. In Terminal, move into the download directory and check every archive:

```sh
cd /path/to/downloads
shasum -a 256 -c Isomera_SPECv2_SHA256SUMS.txt
unzip Isomera_SPECv2_HeldOut_TestData_and_FrozenScores.zip
```

This creates `article_iv_specv2_test_data/`. Keep the three checkpoint ZIPs compressed; the model-application script reads the needed checkpoint directly from them, and the verifier checks all 640 weight hashes without extracting roughly 2.4 GB of weights.

## Path A: reproduce the exact metrics in the paper

This path uses the released frozen prediction scores and binary target labels. It requires Python 3 and the standard library; no GPU or machine-learning packages are needed.

From the Isomera v3 repository root, run:

```sh
python3 main/scripts/verify_article_iv_frozen_results.py \
  --dataset /path/to/downloads/article_iv_specv2_test_data \
  --require-checkpoints \
  --checkpoint-archives /path/to/downloads/Isomera_SPECv2_PretrainedCheckpoints_001.zip \
    /path/to/downloads/Isomera_SPECv2_PretrainedCheckpoints_002.zip \
    /path/to/downloads/Isomera_SPECv2_PretrainedCheckpoints_003.zip
```

The verifier checks all 599 labels and scores across 640 fits, recalculates average precision and thresholded metrics for every fit, checks all 640 checkpoint SHA-256 values and ZIP CRCs, and prints the four headline means:

| Configuration | Mean AP |
|---|---:|
| C0 adjacency alone (`m01_none`) | 0.2612 |
| C0–C5, without DAP (`m63_none`) | 0.2999 |
| DAP alone (`m00_mesh`) | 0.8761 |
| C0–C5 with DAP (`m63_mesh`) | 0.8788 |

This reproduces the table from frozen outputs. It does not execute new neural inference or refit models. The archived weights let users inspect and run trained models separately.

## Path B: apply one trained model to candidate pairs

The inference script uses Isomera's graph encoder to materialize C0–C5, calculates DAP when enabled by the selected checkpoint, loads the checkpoint, and writes one score and thresholded review-candidate decision per input pair. The test data provides a complete example. From the Isomera v3 root, run:

```sh
PYTHONHASHSEED=0 python3 main/scripts/apply_article_iv_checkpoint.py \
  --graph /path/to/downloads/article_iv_specv2_test_data/test_graphs/graph_SOR16_D1_seed42.gml \
  --pairs /path/to/downloads/article_iv_specv2_test_data/test_pairs.csv \
  --graph-id graph_SOR16_D1_seed42 \
  --model-id m63_mesh_s42 \
  --dataset /path/to/downloads/article_iv_specv2_test_data \
  --checkpoint-archives /path/to/downloads/Isomera_SPECv2_PretrainedCheckpoints_001.zip \
    /path/to/downloads/Isomera_SPECv2_PretrainedCheckpoints_002.zip \
    /path/to/downloads/Isomera_SPECv2_PretrainedCheckpoints_003.zip \
  --output ./article_iv_scores.csv --device cpu
```

The candidate CSV must have `node_a,node_b` columns. It may also have `graph_id`; then select one graph with `--graph-id`, as above. For a different graph, provide a GML file and a CSV of candidate node pairs. Nodes must follow the SOR/SOT/SPEC naming contract used by the channel builder. The graph must already be materialized. The script does not connect to an arbitrary database, infer missing dependencies, or calibrate a new threshold.

Use Python with PyTorch and NetworkX for this inference path; the exact-metric verifier in Path A needs neither. Set `PYTHONHASHSEED=0` before Python starts; the script checks this because hash-dependent iteration order affects graph features. `--device cpu` works without a supported GPU. `--device mps` requires a working PyTorch MPS installation and exits with an error rather than silently falling back if MPS is unavailable.

Applying one checkpoint gives one model's predictions. It does not reproduce the five-seed mean AP by itself. A CPU inference run for `m63_mesh_s42` across all five held-out graphs (599 pairs), using the registered Python 3.11.14, PyTorch 2.14.0, NetworkX 3.6.1, and `PYTHONHASHSEED=0`, matched the frozen MPS scores within a maximum absolute difference of 4.2×10⁻⁷ and changed no threshold decisions. Path A remains the exact route for the paper's five-seed table. Other hardware and software versions can change scores near the threshold.

Predictions for a new source graph are not validated business decisions or evidence of generalization. The evaluated data are controlled synthetic lineage scenarios derived from TPC-DS concepts; the benchmark's labels follow its recorded target rule and are not independent business adjudications.

## DataPort Standard: costs and access

Submitting a Standard Dataset is free for the uploader. IEEE DataPort may require a paid subscription for other users to download Standard files; the uploader does not pay the Open Access fee, and Standard is not Open Access. The actual DOI is assigned after submission. See the [IEEE DataPort submission page](https://ieee-dataport.org/submit-dataset).

Before upload, confirm the current DataPort uploader terms and the right to redistribute the TPC-DS-derived artifacts. Add the real DOI to the repository and article after it is assigned.

## Version identity

The pushed Git commit SHA identifies this exact source snapshot and is immutable. A named GitHub release/tag is a human-readable alias to that snapshot; it is optional for downloading source and is not required for the free Standard Dataset submission. No DOI is claimed before the DataPort submission. Add the actual DOI after it is assigned; create a named release only if useful for citation or requested by the journal.
