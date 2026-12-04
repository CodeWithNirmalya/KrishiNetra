# Data for W1

All sources below are public and need **no login**. Datasets are never committed (`raw/` and `processed/` are gitignored).

```
python data/download.py     # fetches into data/raw (about 6 GB)
python data/prepare.py      # maps to classes.json, removes duplicates, writes data/processed
python data/download_farm.py   # second round of photos (see below)
python data/prepare_extra.py   # adds them without changing the existing splits
python data/make_samples.py --out demo_samples   # test photos for the demo page
```

Run both from `model/`.

## Sources and licences

| Key | Dataset | Crops used | Photo type | Licence |
|---|---|---|---|---|
| plantvillage | [PlantVillage, no augmentation](https://data.mendeley.com/datasets/tywbtsjrjv/1) | tomato, potato | lab | CC0 1.0 |
| plantdoc | [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) | tomato, potato | field | CC BY 4.0 |
| tomato_pakistan | [Tomato, Pakistan](https://data.mendeley.com/datasets/3mbnb82mxd) | tomato | field | CC BY 4.0 |
| tomato_netrokona | [Tomato, Netrokona](https://data.mendeley.com/datasets/swtt5wy2pr/1) (resized set) | tomato | field | CC BY 4.0 |
| tomato_diu | [Tomato, DIU](https://data.mendeley.com/datasets/93h9p62kg4/1) | tomato | field | CC BY 4.0 |
| rice_sethy | [Rice Leaf Disease Image Samples](https://data.mendeley.com/datasets/fwcj7stb8r/2) | paddy | field | CC BY 4.0 |
| rice_bd | [RiceLeafBD](https://data.mendeley.com/datasets/kx9rx8p2mz/1) | paddy | field | CC BY 4.0 |
| rice_ricey | [RiceyLeafDisease](https://data.mendeley.com/datasets/t46kkgh2yw/1) (originals) | paddy | field and indoor | CC BY 4.0 |

CC BY 4.0 needs credit: keep this list in `MODEL_CARD.md`.

### Second round (farm photos)

All CC BY 4.0.

| Key | Dataset | Used for | Photo type |
|---|---|---|---|
| potato_indonesia | [Potato, uncontrolled environment](https://data.mendeley.com/datasets/ptz377bwb8) (Healthy, Phytophthora) | **test only** | farm, on the plant |
| rice_dhan | [Dhan-Shomadhan](https://data.mendeley.com/datasets/znsxdctwtt) (field background: brown spot, blast) | half train, half test | paddy field, many leaves |
| potato_irish | [Irish Potato Leaf](https://zenodo.org/records/17553016), a sample (healthy, early blight) | train | farm; early blight leaves laid on soil |
| potato_ethiopia | [Potato healthy and late blight](https://data.mendeley.com/datasets/v4w72bsts5) | train | farm and white board |
| tomato_bd2025 | [Tomato, Bangladesh](https://data.mendeley.com/datasets/jttrv2w27r) | train | picked leaves on white paper |

Looked at and left out: a Bangladeshi potato set made mostly of rotated copies
(`d5b3fzpw3g`), a set collected from Google image searches (`354fsxwccb`, reuse rights doubtful),
and the Irish potato set's late blight sample (small, and many photos did not look like late
blight to us). The Zenodo download was stopped part-way because it was very slow, so a rerun
fetches more early blight photos than the released model saw.

Not used yet: Paddy Doctor (needs a Kaggle login, licence unconfirmed). See [DATASETS.md](DATASETS.md) for other candidates.
