# Naive Bayes Classification and Clustering

Gyan Chandra | CS23I1053 | CS5004 | IIITDM Kancheepuram

## Contents

- [Executed notebook](naive-bayes-and-clustering.ipynb)
- [PDF report](naive-bayes-and-clustering-report.pdf) with definitions, methods, metrics, and plots
- `data/`: original labelled UCI Chess data and two generated synthetic CSVs.
- [Shared data](../data/): original Bank Marketing CSV and exact course Chess transactions.
- `results/`: metrics, CV results, predictions, class reports, mapping, assignments, linkage tables and ten PNG figures.
- `run_notebook.py`: optional Python-only cell runner, so Jupyter is not required for execution.
- `requirements.txt`: tested analysis dependencies. No network is used to load data.

## Run locally (Windows / Linux / macOS)

Open a terminal in `labs/lab-10` after cloning the repository. Keep the notebook, `data/`, and `results/` together.

```bash
python -m pip install -r requirements.txt
python run_notebook.py naive-bayes-and-clustering.ipynb
```

Alternatively, open the notebook in Jupyter or VS Code and select **Run All**.
If needed, install Jupyter separately using `python -m pip install jupyterlab`.
The Python-only runner executes the trusted code cells top-to-bottom and saves actual text/figure outputs into the notebook.
It is not a Jupyter kernel. Do not use it with untrusted notebooks.
The run regenerates results and notebook outputs; the PDF is the report from the delivered verified run.

## Google Colab

Copy the notebook and its `data/` directory to Colab. Add `bank-full.csv` and `chess.txt` from the shared data folder to that `data/` directory, then run the notebook from the directory containing the notebook.
Existing Colab versions may work; the exact tested Python/package versions are listed in the report and `results/summary.json`.

## Important modelling choices

- Bank: custom mixed Gaussian/categorical Naive Bayes; a separate experiment excludes post-call `duration`.
- Chess: the first transaction item is class (1=won, 2=nowin); these two items are not predictors. Every row and category mapping is verified against the original UCI file.
- Hyperparameters are selected with three training-only stratified folds. The test set is untouched until evaluation.
- Synthetic labels are never supplied to clustering or main k selection. They are used only for external evaluation/illustration.
- Four full-data linkage dendrograms, a full Ward tree and a labelled 24-point illustrative tree are included.

## Sources and attribution

- Bank: https://archive.ics.uci.edu/dataset/222/bank+marketing (Moro, Rita and Cortez; DOI 10.24432/C5K306; CC BY 4.0).
- Chess: https://archive.ics.uci.edu/dataset/22/chess+king+rook+vs+king+pawn (Shapiro; DOI 10.24432/C5DK5C; CC BY 4.0).
- Course transaction format: https://fimi.uantwerpen.be/data/ (UCI preparation by Roberto Bayardo).
- Library algorithms: scikit-learn and SciPy official documentation, linked in the notebook.
