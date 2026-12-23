# Attack-type classification of system logs with small language models

Research code, work in progress. No results have been published from this repository yet.

## Data

The main dataset is the [AIT Log Data Set V2.1](https://zenodo.org/records/19483937) (CC BY-NC-SA 4.0):
eight simulated enterprise networks with line-level attack labels. Raw data is not stored here.
The archives without packet captures take about 6.4 GB in total.

```bash
pip install -r requirements.txt
python scripts/download_ait.py --all          # or name single scenarios
python scripts/label_inventory.py data/raw/*_no-pcaps.zip
```

The first script checks every archive against the MD5 published on Zenodo. The second counts attack
labels per scenario, log file and label, and writes `results/label_inventory.csv`.

## Tests

```bash
python -m pytest -q
```

## Dataset reference

M. Landauer, F. Skopik, M. Frank, W. Hotwagner, M. Wurzenberger, A. Rauber. "Maintainable Log Datasets for
Evaluation of Intrusion Detection Systems." IEEE Transactions on Dependable and Secure Computing, 20(4),
3466–3482, 2023. https://doi.org/10.1109/TDSC.2022.3201582
