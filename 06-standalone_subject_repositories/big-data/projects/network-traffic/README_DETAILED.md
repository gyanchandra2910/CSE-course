# Detailed project README

This project studies normal and attack flows in UNSW-NB15. Frequent pattern mining describes common combinations. Clustering describes groups of similar flows. Classification predicts the binary attack label. The notebook contains the code, checks and measured outputs.

| File | Purpose |
|---|---|
| [Notebook](network-traffic-analysis.ipynb) | Complete project with saved tables and figures |
| [Report](network-traffic-report.pdf) | PDF with measured results |
| [LaTeX source](report/main.tex) | Editable report and original plot assets in its `images` folder |
| [Dependencies](requirements.txt) | Base Python packages for the notebook |

Compile the report from `report/`. Its cover uses the [shared institute logo](../assets/iiitdm-logo.png).

## Run the notebook

The saved run used CPython 3.13.12. In an existing project environment, use the first command below. To create a fresh Windows environment with `uv`, use the second block.

```powershell
python -m pip install -r requirements.txt
```

```powershell
uv venv --python 3.13.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

Open the notebook from the project folder, select the environment as its kernel and run all cells. The notebook reuses matching local CSVs or downloads the two pinned files. Measured elapsed time for the saved notebook was **300.3 seconds**.

The parallel experiment uses Java 17 or 21 and `pyspark==4.1.1` in the same Python environment. Add Java to `PATH` or set `JAVA_HOME` before launching Jupyter. The base experiments use `requirements.txt`.

```powershell
python -m pip install pyspark==4.1.1
```

Saved run used Spark 4.1.1 in `local[2]`. FP-Growth itemsets and counts agreed across all runs. The DBSCAN comparisons matched core points, noise and group assignments (ARI 1.00). Both benchmark inputs are bounded training samples. Each measured timing is a median of three runs, with Spark startup and warm-up recorded separately.

## Dataset and split

- [Official UNSW-NB15 documentation](https://research.unsw.edu.au/projects/unsw-nb15-dataset)
- [Mireu-Lab/UNSW-NB15 CSV source](https://huggingface.co/datasets/Mireu-Lab/UNSW-NB15)

| Role | Local file | Raw rows |
|---|---|---:|
| Training | `data/UNSW_NB15_training-set.csv` | 175,341 |
| Testing | `data/UNSW_NB15_testing-set.csv` | 82,332 |

The notebook pins the mirror revision and verifies the SHA-256, schema and row counts before using a file. It preserves matching files and reports conflicts. Use the official documentation for dataset attribution and use terms.

Record identity uses the 42 traffic predictors. The cleaning policy removes conflicting training identities, duplicate predictor rows and training rows with a matching test identity. Valid large values are retained. It leaves **99,607** eligible training flows. The seed-42 stratified split has **79,685** fit and **19,922** validation rows. The model predictors exclude `id`, `attack_cat` and `label`.

Fitted settings use validation macro F1, with ROC-AUC as a tie break. Selected models refit on all eligible training rows. The final test uses all 82,332 valid rows. A separate sensitivity check keeps the first example per predictor identity (53,946 test rows). The training population reflects this cleaning policy, which matters when comparing against other UNSW-NB15 results.

## Mining, genetic search and clustering

- The original five miners use 5,000 training transactions, eight items per row and a maximum length of three. The support grid is `.20`, `.30` and `.40`. DHP and Partition Apriori reproduce counts of 66, 18, 13 on these same inputs.
- A-Close and Pincer Search are checked against exhaustive counts on 1,000 flows and 12 items, with all lengths in that vocabulary searched. Both the original and advanced algorithms have small-case checks in the notebook.
- Genetic search applies roulette-wheel selection, one-point crossover and bit mutation on an inner training split. It chose **23/42** raw features. A matched random search uses the same number of distinct fitness evaluations. The result is compared with a fixed Gini tree using all features.
- The MLP fits imputation, scaling and categorical encoding on training rows. The notebook also includes AND, OR, XOR, a gradient check and a Bucket Brigade credit trace.
- Clustering uses 1,400 training-fit flows. K-means chooses `k=2` by silhouette, with the same number of groups used for the hierarchical comparison. DBSCAN marks 468 points as noise. Training labels are added only to interpret the groups after fitting.
- The distance experiments compare numeric distances, Jaccard and Gower on traffic flows. Hamming counts bit differences in feature masks. The local processing block compares the Spark and serial versions when the optional runtime is available.

## Saved test results

Random Forest was selected on validation and achieved **87.12% test accuracy**, **0.8649 macro F1** and **0.9814 ROC-AUC**.

| Model | Accuracy | Macro F1 | ROC-AUC | Average precision | Fit (s) | Predict (s) |
|---|---:|---:|---:|---:|---:|---:|
| Majority baseline | 0.4494 | 0.3101 | 0.5000 | 0.5506 | 0.0023 | 0.0008 |
| Tree Gini | 0.8737 | 0.8683 | 0.9584 | 0.9474 | 6.3360 | 0.2059 |
| Tree Entropy | 0.8778 | 0.8735 | 0.9357 | 0.9148 | 7.6364 | 0.2092 |
| Mixed Naive Bayes | 0.7793 | 0.7559 | 0.8652 | 0.8903 | 0.8399 | 0.1998 |
| Random Forest | 0.8712 | 0.8649 | 0.9814 | 0.9855 | 54.5103 | 0.6674 |
| Fixed Gini (all) | 0.8703 | 0.8643 | 0.9796 | 0.9816 | 3.6146 | 0.1837 |
| GA Gini | 0.8533 | 0.8461 | 0.9698 | 0.9744 | 1.9441 | 0.1083 |
| MLP | 0.8593 | 0.8517 | 0.9798 | 0.9846 | 4.6629 | 0.1559 |

The largest observed test macro F1 was from **Tree Entropy**. The largest observed test ROC-AUC was from **Random Forest**. The notebook includes confusion matrices, repeated-row sensitivity, per-attack-family recall and clustering profiles.
