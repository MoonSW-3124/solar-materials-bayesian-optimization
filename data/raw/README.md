# Raw data provenance

## Dataset

- Name: `matbench_expt_gap`
- Official benchmark source: [Materials Project Matbench Benchmark Info](https://github.com/materialsproject/matbench/blob/main/docs/Benchmark%20Info/matbench_v0.1/index.html)
- Official direct download: <https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz>
- Original Expt Gap Data record: [Figshare Expt Gap Data, article 7289687](https://figshare.com/articles/dataset/Expt_Gap_Data/7289687)
- Dataset metadata: [Matbench v0.1 dataset metadata](https://github.com/materialsproject/matbench/blob/main/matbench/matbench_v0.1_dataset_metadata.json)
- Task: composition-based regression of experimental band gap
- Target: `gap expt`
- Unit: eV

## Original source and license notice

The original Expt Gap Data Figshare record identifies the dataset with an **MIT License**. The Matbench task used in this project is a curated 4,604-composition benchmark derived from the broader experimental band-gap data; the raw file retained here was downloaded from the official Matbench endpoint above. The Figshare record and Matbench provenance are both retained so that the source and license notice remain visible.

Original paper associated with the Expt Gap Data record:

> Ya Zhuo, Aria Mansouri Tehrani, and Jakoah Brgoch, “Predicting the Band Gaps of Inorganic Solids by Machine Learning,” *The Journal of Physical Chemistry Letters* 2018, 9(7), 1668–1673. DOI: [10.1021/acs.jpclett.8b00124](https://doi.org/10.1021/acs.jpclett.8b00124).

Redistribution should retain this citation and the MIT License notice. The project does not commit the raw or processed dataset files; it preserves the download method, provenance, and checksum instead.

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
