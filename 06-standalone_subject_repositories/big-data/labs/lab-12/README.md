# CS5004 · Lab Assignment 12

Gyan Chandra · CS23I1053 · IIITDM Kancheepuram

## Contents

- [Executed notebook](genetic-algorithms-and-spark.ipynb) for Questions 1–4
- [Lab report](genetic-algorithms-and-spark-report.pdf) with results and figures
- [Original FIMI Chess transactions](../data/chess.txt)
- [Python dependencies](requirements.txt)

## Run

1. Use Python 3.10–3.12 with Java 17 or 21 on `PATH` or with `JAVA_HOME` set.
2. In local Jupyter, install the requirements using the notebook kernel's Python and run all cells from this folder. In Colab, start with the notebook's setup cell. Java must already be available.
3. The notebook reads the original Chess transactions from the shared lab data when available. Colab can use the embedded copy.
4. Q3 starts a fresh Spark `local[2]` session and stops it after the benchmark. If a previous run was interrupted, stop the old session or restart the kernel.

## Notes

  Report timings are from the saved execution, not fixed expected values.
  Runtime, startup and setup costs depend on your host. Spark's DBSCAN is a
  hybrid: worker neighbourhood queries, then global driver reconciliation.
  Increased benchmark row counts use repeated workload data with the design
  documented in the notebook; they are not new independent observations.

## Data credit

  chess.txt: Lab 6 copy from the Frequent Itemset Mining Dataset Repository,
  https://fimi.uantwerpen.be/data/. Prepared by Roberto Bayardo from UCI data.
  Iris, Wine, Breast Cancer and Digits are bundled with scikit-learn.
