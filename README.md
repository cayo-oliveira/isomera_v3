# Isomera v3

<p align="center">
  <strong>A reproducible workbench for finding duplicate tables from data lineage, graph evidence and trainable neural models.</strong>
</p>

<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white"></a>
  <a href="https://streamlit.io/"><img alt="Streamlit" src="https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-MIT-green"></a>
  <a href="https://www.modcs.org/"><img alt="MoDCS" src="https://img.shields.io/badge/MoDCS-CIn%2FUFPE-blue"></a>
  <a href="https://www.linkedin.com/in/cayo-oliveira/"><img alt="LinkedIn" src="https://img.shields.io/badge/LinkedIn-Cayo%20Oliveira-0A66C2?logo=linkedin&logoColor=white"></a>
</p>

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/sor16_lineage_graph.png" alt="SOR16 lineage graph in Isomera" width="82%">
</p>

## Why Isomera exists

In a real data platform, the same business table can appear more than once. One team creates a customer summary. Another team creates a similar customer summary for a different dashboard. A third team builds a sales aggregate that already exists somewhere else, but with another name, another transformation path or another semantic layer.

At first, this looks like a naming problem. In practice, it is a lineage problem. To decide whether two tables are duplicates, we need to know where they came from, which transformations produced them, which layer they belong to and how their neighborhoods compare inside the data architecture.

**Isomera** was built for that inspection. It turns tables and transformations into lineage graphs, compares candidate duplicate pairs with deterministic and neural models, shows the evidence behind the decision and stores enough metadata to reproduce the result later.

For a data engineer, the practical question is:

> "Can I take my lineage graph, run detectors over candidate table pairs, inspect why a pair was flagged, and reuse the model or the idea in my own environment?"

Isomera v3 is the public executable package for that workflow.

> [!TIP]
> **What makes Isomera useful quickly:** it runs several detector families in the same interface, including VF2, Node Match, GNN/GIN, Vanilla VMamba, VMamba-Mesh, VMamba-T and VMamba-Mesh-T. You can inspect packaged benchmarks, create new benchmark scenarios, validate duplicate-pair labels, register or route `.pkl` model artifacts, train supported model campaigns when dependencies are installed, and use optional LLM/OpenAI-assisted flows to help propose or review benchmark pairs when you provide an API key.

## The core idea

Isomera represents a data architecture as a directed graph. In the packaged benchmarks, nodes usually appear as:

- **SOR**, operational source or raw-system extract;
- **SOT**, transformation or trusted intermediate table;
- **SPEC**, semantic product or analytical table.

Edges represent dependency: one table was created from, joined with, filtered from or aggregated from another table. Once the architecture is represented as a graph, duplicate-table detection becomes a pair problem: given two candidate nodes or subgraphs, decide whether they represent the same structural or semantic object.

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/sor16_adjacency_matrix.png" alt="SOR16 adjacency matrix" width="72%">
</p>

This is where Isomera goes beyond a drawing tool. It can run exact graph baselines, graph neural baselines, deterministic VMamba-Mesh scoring and trainable PyTorch models over the same benchmark contract. The same pair can be inspected as a graph, as an adjacency matrix, as a six-channel tensor, as a model score and as an interpretability image.

## From graph to model evidence

The VMamba-Mesh representation converts each local lineage context into six channels:

| Channel | Meaning |
| --- | --- |
| C0 | forward adjacency, preserving original edge direction |
| C1 | reverse adjacency, allowing the model to read dependency in the opposite direction |
| C2 | layer diagonal, marking SOR, SOT and SPEC positions |
| C3 | degree fingerprint, exposing local connectivity and fan-in/fan-out |
| C4 | lineage-route bias, helping the scan follow meaningful data-flow routes |
| C5 | sparse mask, separating real graph cells from empty/padded cells |

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/sor16_tensor_channels_6ch.png" alt="Six tensor channels" width="92%">
</p>

A deterministic model can use these channels to compute a structural score. A trainable model can read them through a neural pipeline inspired by VMamba and visual state-space models:

```text
graph pair
-> CanonSort
-> C0-C5 tensor channels
-> patch embedding
-> VSS/SS2D-style blocks
-> pooling
-> neural pair head
-> logit
-> sigmoid
-> duplicate score
-> threshold
-> duplicate / non-duplicate
```

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/vmamba_mesh_dual_architecture.png" alt="VMamba-Mesh and VMamba-Mesh-T architecture" width="92%">
</p>

That means the output is not only a label. The app can show the score, the threshold, the model family, the device used, the benchmark scenario, the files generated and, when available, saliency maps showing which tensor regions affected the local decision.

## What you can do with Isomera

Isomera is organized as one Streamlit workspace. The main capabilities are:

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/app_screenshots/isomera_home.png" alt="Isomera Home workspace" width="92%">
</p>

| Area | What it does |
| --- | --- |
| **Home** | Gives the starting point for benchmark execution, scenario design, model study and administration. |
| **Benchmark & Examples** | Runs curated benchmark datasets, compares algorithms, inspects scenarios, checks metrics and opens the Article Reproducibility flow. |
| **Scenario Studio** | Loads or creates custom graph scenarios, validates labels, inspects table pairs, trains model artifacts and publishes curated scenarios into the benchmark area. |
| **Study Lab** | Explains model families, VMamba/VMamba-Mesh concepts, tensor channels, deep-learning workflows, model reports and interpretability packages. |
| **Deep Learning Workbench** | Lets the user select benchmark, scenario, pair and model family, then compare model behavior with lightweight parameter changes. |
| **Model Reports** | Opens stored campaign reports, including deterministic adapters, VMamba-T, VMamba-Mesh-T, CPU/MPS comparisons and ablation evidence. |
| **Model Interpretability** | Loads a selected scenario/pair and renders graph, adjacency matrix, tensor channels, score, threshold, decision and saliency artifacts. |
| **Model Lab** | Lists available detectors and `.pkl` model artifacts, validates pickles and shows benchmark-to-model routing. |
| **Research Reports** | Opens generated CSV, JSON, Markdown, figures, manifests and reproduction packages from previous runs. |
| **Admin** | Shows backend status, scenario warehouse information, model artifacts, connection profiles and runtime settings. |
| **Logs** | Displays structured app and terminal logs for debugging and audit. |
| **Help** | Shows the VMamba-Mesh presentation and the technical documentation hub inside the app. |
| **About** | Documents version, authorship, research context and feature notes. |

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/app_screenshots/isomera_study_lab.png" alt="Isomera Deep Learning Workbench" width="92%">
</p>

In short, Isomera can be used to:

- inspect lineage graphs and adjacency matrices;
- run duplicate-table detection benchmarks;
- compare VF2, Node Match, GNN/GIN, Vanilla VMamba, VMamba-Mesh, VMamba-T and VMamba-Mesh-T;
- validate and route stored `.pkl` model artifacts;
- train or inspect model campaigns when the required dependencies are available;
- open benchmark reports and reproducibility manifests;
- generate or inspect graph tensors and channel maps;
- inspect local interpretability through input-gradient saliency;
- compare quality metrics such as Jaccard and efficiency metrics such as SF-Jaccard;
- save outputs as CSV, JSON, Markdown, figures and manifests;
- use the packaged examples as a template for applying the same idea to a company lineage environment.

## Model families included

| Family | What it is useful for |
| --- | --- |
| **VF2** | Exact or near-exact graph matching. Good as an auditable deterministic baseline. |
| **Node Match** | Rule-based node and edge comparison. Useful when labels and local structure are reliable. |
| **GNN/GIN** | Graph neural pair classification artifacts. Useful for learned graph embeddings under imbalance. |
| **Vanilla VMamba** | Neural tensor route using adjacency channels C0/C1. Useful as the closer comparison to image-like VMamba input. |
| **VMamba-Mesh adapter** | Deterministic six-channel score. Fast and easy to audit. Useful as a first-pass operational detector. |
| **VMamba-T** | Trainable PyTorch model using C0/C1. Useful for testing whether neural learning helps beyond deterministic scoring. |
| **VMamba-Mesh-T** | Trainable PyTorch model using C0-C5. Useful for the full lineage-aware neural path with saliency support. |

The public package includes stored model artifacts and reports. A user can inspect the pickles, load the same benchmark routing and adapt the architecture for another lineage source.

## Applying the idea in another environment

A company does not need to copy the benchmark exactly. The important contract is simple:

1. Export lineage as a graph: tables are nodes, dependencies are directed edges.
2. Define candidate pairs: which tables should be compared.
3. Label a small set of known duplicate and non-duplicate pairs for validation or training.
4. Convert each pair context into an ordered matrix or C0-C5 tensor.
5. Run a deterministic detector, a stored pickle or a trainable model.
6. Review score, threshold, predicted label and interpretability artifacts.
7. Save the run manifest so the decision can be repeated later.

Inside this repository, the implementation points are:

```text
main/core/                             graph, benchmark, persistence and model logic
main/core/algorithms/                  detector implementations and model wrappers
main/data/architectures/               packaged benchmark graphs, labels and artifacts
main/data/research_reports/            stored campaign outputs surfaced by the UI
main/docs/tech_hub/                    technical documentation for adapting the system
```

If your environment already has lineage metadata from a catalog, orchestration tool or warehouse audit logs, the practical adaptation is to map that metadata into Isomera-style graph files and then reuse the model interface or the tensorization idea.

## Benchmarks packaged in the app

The repository includes curated benchmark families so a user can test the idea before adapting it to a company environment. `TPC-DS (default)` is the original executable benchmark family. `TPC-DS GenAI SPEC v2` focuses on semantic-product duplicates in the SPEC layer and was built with generated candidate pairs followed by validation. `TPC-DS GenAI Full Lineage` expands the comparison to SOR, SOT and SPEC nodes, which is harder because it mixes operational sources, transformations and semantic outputs.

Inside `Benchmark & Examples`, the user can select a benchmark, inspect scenarios, run detector families, compare metrics, open article-style reproducibility manifests and save auditable outputs. When an OpenAI key is configured, LLM-assisted workflows can help propose or review candidate benchmark pairs; Isomera still keeps the graph, labels, metrics and manifests as the auditable layer.

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/app_screenshots/isomera_benchmark_examples.png" alt="Isomera Benchmark and Article Reproducibility workspace" width="92%">
</p>

## What you can reproduce

The public repository packages evidence for the final VMamba-Mesh study:

- benchmark scenarios for SPEC v2 and Full Lineage;
- deterministic and trainable model reports;
- stored model artifacts and manifests;
- score, threshold and decision traces;
- tensor-channel visualizations;
- input-gradient saliency for the SOR16-D1 example;
- CSV, JSON and Markdown outputs generated by the reproducibility flow.

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/spec_v2_jaccard_comparison.png" alt="SPEC v2 Jaccard comparison" width="47%">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/spec_v2_sf_jaccard_comparison.png" alt="SPEC v2 SF-Jaccard comparison" width="47%">
</p>

Jaccard measures quality over predicted duplicate pairs. SF-Jaccard combines correct duplicate identification with runtime, so it is useful when the operational question is not only "which model is more accurate?" but also "which model can scan more candidates per second?".

## Article IV · reproduce the channel and DAP results

This release gives you two ways to work with the final SPEC v2 evaluation. **To reproduce the exact numbers in the paper**, use the frozen predictions and the verifier. **To score candidate pairs yourself**, load one of the already-trained checkpoints with the Isomera inference command. No training is needed for either path.

### What to download

The source code and inference tools are in this repository. The test graphs, labeled candidate pairs, frozen scores, and trained model weights are in the companion IEEE DataPort Standard Dataset. Download its four archives and `Isomera_SPECv2_SHA256SUMS.txt`; the DOI link will be added here after the dataset is submitted.

| Archive | What it contains |
|---|---|
| `Isomera_SPECv2_HeldOut_TestData_and_FrozenScores.zip` | Five held-out graphs, 599 labeled pairs, frozen scores for all 640 fits, metrics, checkpoint index, and data dictionary. |
| `Isomera_SPECv2_PretrainedCheckpoints_001.zip` | 214 ready-to-use model checkpoints. |
| `Isomera_SPECv2_PretrainedCheckpoints_002.zip` | 214 ready-to-use model checkpoints. |
| `Isomera_SPECv2_PretrainedCheckpoints_003.zip` | 212 ready-to-use model checkpoints. |

Check each archive with `shasum -a 256 -c Isomera_SPECv2_SHA256SUMS.txt`. Extract only the test-data archive; the checkpoint archives can stay compressed.

**What the article table represents.** The table summarizes five saved seeds and 640 model fits. Use the frozen-score verifier to reproduce the complete table. Applying one checkpoint produces the result for one configuration and one seed. To apply a model to another database, first materialize it as a directed lineage graph in GML and supply its candidate pairs in a CSV with `node_a,node_b` columns, following the encoder's node conventions. The inference command does not connect directly to arbitrary databases or infer missing lineage.

### Path A · verify the exact paper results

From the Isomera v3 repository root, run the standard-library verifier:

```sh
python3 main/scripts/verify_article_iv_frozen_results.py \
  --dataset /path/to/article_iv_specv2_test_data \
  --require-checkpoints \
  --checkpoint-archives /path/to/Isomera_SPECv2_PretrainedCheckpoints_001.zip \
    /path/to/Isomera_SPECv2_PretrainedCheckpoints_002.zip \
    /path/to/Isomera_SPECv2_PretrainedCheckpoints_003.zip
```

It checks all 599 labels and scores for 640 fits, recomputes the per-fit and headline metrics, and validates the SHA-256 hashes of all 640 weights inside the archives. It prints AP 0.2612 for C0, 0.2999 for C0–C5 without DAP, 0.8761 for DAP alone, and 0.8788 for C0–C5 with DAP. This exact route needs no GPU, model training, or Python packages beyond the standard library.

### Path B · apply one trained model to candidate pairs

The repository also includes `main/scripts/apply_article_iv_checkpoint.py`. It loads one checkpoint, constructs the six graph channels and, when selected, the DAP vector from a GML graph, scores the requested candidate pairs, and writes scores and decisions to CSV. The included test graph and candidate-pair file provide a worked example:

```sh
PYTHONHASHSEED=0 python3 main/scripts/apply_article_iv_checkpoint.py \
  --graph /path/to/article_iv_specv2_test_data/test_graphs/graph_SOR16_D1_seed42.gml \
  --pairs /path/to/article_iv_specv2_test_data/test_pairs.csv \
  --graph-id graph_SOR16_D1_seed42 \
  --model-id m63_mesh_s42 \
  --dataset /path/to/article_iv_specv2_test_data \
  --checkpoint-archives /path/to/Isomera_SPECv2_PretrainedCheckpoints_001.zip \
    /path/to/Isomera_SPECv2_PretrainedCheckpoints_002.zip \
    /path/to/Isomera_SPECv2_PretrainedCheckpoints_003.zip \
  --output ./article_iv_scores.csv --device cpu
```

For this inference path, use the Isomera v3 source plus Python with PyTorch and NetworkX. Start Python with `PYTHONHASHSEED=0`; the script enforces this reproducibility requirement. You can replace `--graph` and `--pairs` with a GML lineage graph and a CSV containing `node_a,node_b` columns. Nodes must follow the SOR/SOT/SPEC naming contract used by the encoder. The graph must already be materialized; this command does not connect to arbitrary databases or infer missing lineage. Use `--device mps` only on a machine with working PyTorch MPS; the command stops if MPS is unavailable and never silently falls back to CPU.

Applying one checkpoint produces scores for that model and graph. It does not, by itself, reproduce the paper's five-seed mean AP; use Path A for the exact reported table. A CPU inference run for `m63_mesh_s42` across all five held-out graphs (599 pairs), with the registered Python 3.11.14, PyTorch 2.14.0, NetworkX 3.6.1, and `PYTHONHASHSEED=0`, matched frozen MPS scores within 4.2×10⁻⁷ maximum absolute difference and changed no threshold decisions. Other hardware and software versions may produce different scores. The model was evaluated on controlled, TPC-DS-derived SPEC v2 scenarios; predictions on a new database are not validated business decisions or evidence of generalization.

### Dataset access and scope

IEEE DataPort Standard Dataset submission is free for the uploader. Downloading Standard files may require the downloader to have a paid IEEE DataPort subscription; Standard is not Open Access. SPEC v2 is a controlled synthetic lineage benchmark, not an original TPC-DS database or production-bank data. Its labels follow the benchmark's recorded rule, not independent business adjudication.

The full walkthrough and archive dictionary are in [`main/docs/ARTICLE_IV_REPRODUCTION.md`](main/docs/ARTICLE_IV_REPRODUCTION.md). The pushed Git commit SHA pins this source version. Add the dataset DOI after it is assigned; a named GitHub release is an optional readable alias, not a submission fee or a prerequisite for the free Standard upload.

## Quick start

```bash
git clone https://github.com/cayo-oliveira/isomera_v3.git
cd isomera_v3
./launch_isomera.command
```

Open:

```text
http://localhost:8501
```

On macOS, you can also use:

```bash
./launch_isomera.command
```

The macOS launcher is version 1.3.0 (the application release remains 2.5.0). It writes a full session log to `main/logs/isomera_launcher_*.log` and a Streamlit child log to `main/logs/streamlit_launch_*.log`. Its managed Python environment lives at `~/Library/Application Support/Isomera/venvs/isomera_v3`, outside the iCloud-synced repository. It reuses a healthy environment and only rebuilds its managed environment if dataless files are detected; it does not download a venv from iCloud. Dependency installation streams package lookup, byte-based download progress, installation messages, and periodic elapsed-time status to the terminal/log. A legacy repository `.venv` is removed only if dataless and verified generated, Git-ignored, and untracked. It performs nine visible startup steps, terminates only a stale Streamlit process whose absolute entrypoint belongs to this repository, selects another free local port if 8501 is occupied, and does not terminate unrelated applications or databases already running. `--check-only` performs preflight without process/database side effects or environment changes.

## Suggested first walkthrough

After opening the app:

1. Go to `Help -> VMamba-Mesh Presentation` for the problem, architecture and result story.
2. Go to `Study Lab -> Deep Learning Workbench` and select `tpc_ds_genai_spec_v2`.
3. Inspect `graph_SOR16_D1_seed42`.
4. Compare `Vanilla VMamba baseline` and `VMamba-Mesh Isomera adapter`.
5. Open `Study Lab -> Model Reports` and inspect stored VMamba-T / VMamba-Mesh-T campaigns.
6. Open `Study Lab -> Model Interpretability`, select the SOR16-D1 pair and inspect graph, matrix, C0-C5 channels, score, threshold and saliency.
7. Open `Benchmark & Examples -> Article Reproducibility` and run the packaged reproduction flow.
8. Open `Research Reports` to inspect saved outputs.

<p align="center">
  <img src="main/docs/presentations/vmamba_mesh_assets/final_paper_figures/sor16_neural_saliency.png" alt="SOR16 neural saliency" width="78%">
</p>

## Repository map

```text
main/ui/app.py                         Streamlit app entry point
main/core/                             Graph, benchmark, model and persistence logic
main/core/algorithms/                  VF2, Node Match, GNN, VMamba and VMamba-Mesh routes
main/scripts/                          Launch and reproducibility helpers
main/data/architectures/               Packaged benchmarks, labels and model artifacts
main/data/tpcds_postgres/              PostgreSQL scenario manifests and schema files
main/data/article_evidence/            Packaged reproducibility evidence used by the app
main/data/research_reports/            Stored reports surfaced in the UI
main/docs/                             Public technical documentation and presentation assets
.github/knowledge_bases/               Knowledge base files shown in Study Lab help
```

This public repository intentionally excludes the private research workspace, notebooks, manuscript work directories, local virtual environments, runtime logs and caches. The goal is to keep the package runnable, reviewable and easier to reuse.

## Requirements

Recommended:

- macOS or Linux;
- Python 3.11+;
- Git;
- internet access for the first dependency installation.

Optional:

- PostgreSQL 16 for materialized TPC-DS inspection;
- MySQL for backend demonstrations;
- Apple Silicon MPS or another PyTorch-supported device for neural experiments.

Packaged benchmarks can be inspected without manually creating databases first. Database-backed flows require local database services.

## Research context

Isomera v3 was developed in the context of graduate research at the **Centro de Informatica da Universidade Federal de Pernambuco (CIn/UFPE)** and the **[MoDCS Research Group](https://www.modcs.org/)**.

The MoDCS public site presents the group as a CIn/UFPE research group with projects, publications, theses, dissertations, courses and WMoDCS activities. In this repository, MoDCS is the research context for the data-lineage, governance and reproducible-modeling work packaged in Isomera.

**Authors and contacts**

- **Cayo Oliveira**, developer and graduate researcher, CIn/UFPE.  
  Email: [cflo@cin.ufpe.br](mailto:cflo@cin.ufpe.br), [cayo07@gmail.com](mailto:cayo07@gmail.com).  
  LinkedIn: [cayo-oliveira](https://www.linkedin.com/in/cayo-oliveira/).
- **Prof. Jamilson Dantas**, advisor, CIn/UFPE.  
  Email: [jrd@cin.ufpe.br](mailto:jrd@cin.ufpe.br).
- **MoDCS Research Group**, CIn/UFPE: <https://www.modcs.org/>.

## Citation

If you use this software in academic work, cite Isomera, Cayo Oliveira, Prof. Jamilson Dantas, CIn/UFPE and the associated MoDCS/CIn-UFPE research artifacts on data lineage, duplicate-table detection and VMamba-Mesh reproducibility.

A formal citation file can be added after final publication metadata is available.

## License

Released under the MIT License. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
