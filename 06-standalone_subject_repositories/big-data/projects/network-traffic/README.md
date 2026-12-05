# Network Traffic Pattern Mining and Intrusion Classification

An end semester project for **Analytics and Systems of Big Data**, IIITDM Kancheepuram.
**Gyan Chandra (CS23I1053)** and **Aluri Venkat Vaibhav (CS23I1040)**.

We use UNSW-NB15 to mine traffic patterns, compare intrusion classifiers, select features with a genetic algorithm and group similar flows.

- [Executed notebook](network-traffic-analysis.ipynb)
- [Extended submission notebook](network-traffic-extended-submission.ipynb) with the Bucket Brigade classifier and divisive clustering
- [Final report](network-traffic-report.pdf)
- [Detailed project README](README_DETAILED.md)

Random Forest was selected on validation and achieved **87.12% test accuracy**, **0.8649 macro F1** and **0.9814 ROC-AUC**.

Use Python 3.13.12, install `requirements.txt`, and run the notebook from this folder. Missing CSVs are downloaded and verified automatically. The detailed README explains the optional local Spark setup.
