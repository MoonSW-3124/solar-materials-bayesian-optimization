# Raw data provenance

## Dataset

- Name: `matbench_expt_gap`
- Official benchmark source: [Materials Project Matbench Benchmark Info](https://github.com/materialsproject/matbench/blob/main/docs/Benchmark%20Info/matbench_v0.1/index.html)
- Official direct download: <https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz>
- Dataset metadata: [Matbench v0.1 dataset metadata](https://github.com/materialsproject/matbench/blob/main/matbench/matbench_v0.1_dataset_metadata.json)
- Task: composition-based regression of experimental band gap
- Target: `gap expt`
- Unit: eV

## Download method

The original compressed JSON was downloaded without modification using the project shell:

```bash
mkdir -p data/raw
curl -fL --retry 3 \
  --output data/raw/matbench_expt_gap.json.gz \
  https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz
gzip -t data/raw/matbench_expt_gap.json.gz
```

The downloaded file is retained as the raw source. No synthetic or transformed data is stored here.

## Integrity

- File: `matbench_expt_gap.json.gz`
- SHA-256: `783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`
