# Data for W1

All sources below are public and need **no login**. Datasets are never committed (`raw/` and `processed/` are gitignored).

```
python data/download.py     # fetches into data/raw (about 6 GB)
python data/prepare.py      # maps to classes.json, removes duplicates, writes data/processed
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

Not used yet: Paddy Doctor (needs a Kaggle login, licence unconfirmed). See [DATASETS.md](DATASETS.md) for other candidates.
