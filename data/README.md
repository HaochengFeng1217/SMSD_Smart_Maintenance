# Local data only

Use `raw/` for the acquired AI4I 2020 CSV and `processed/` for generated tables/splits. Both directories retain only `.gitkeep` in Git. Never force-add raw data. Small hand-written JSON contract fixtures live under `docs/contracts/examples/` and are explicitly illustrative.

Before experiments, record the approved source, license, acquisition date, file name, checksum and row/column description in a reviewed provenance note. See `docs/reproducibility.md`. No dataset is included or downloaded here.

Step 1/2 update: the requested Kaggle CSV was acquired locally and remains ignored.
See `docs/data-provenance.md` for source and SHA-256, and `ml/README.md` for fresh-clone
instructions. The English notebook computes all statistics from the local file.
