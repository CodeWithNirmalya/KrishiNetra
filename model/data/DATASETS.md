# Candidate datasets for W1

Checked on 2026-12-03. Licences marked **(API)** were read from the repository's own API (Mendeley Data, Zenodo, GitHub). Image counts are what each source states; we have not counted them ourselves yet. Nothing here is downloaded.

## Why PlantVillage + PlantDoc is not enough

- PlantVillage: about 54,000 images, all taken in a lab on plain backgrounds. Models trained on it alone drop sharply on field photos.
- PlantDoc: about 2,600 field images over 27 classes, so only a few dozen per class. It has no healthy potato and no healthy maize class.
- Neither has rice (paddy), the main crop for our Tamil Nadu users, or Indian field conditions.

## Shortlist

### Field images, India

| Dataset | Crops and classes | Size (stated) | Where taken | Licence | Link |
|---|---|---|---|---|---|
| Paddy Doctor | Paddy: 12 diseases + normal (blast, brown spot, bacterial leaf blight, tungro, and more) | 16,225 images | Paddy fields near Tirunelveli, Tamil Nadu; labelled with an agricultural officer | Website code is Apache-2.0 (API); **dataset licence not confirmed**. Check IEEE DataPort or Kaggle terms before use | [paddydoc.github.io](https://paddydoc.github.io), [arXiv 2205.11108](https://arxiv.org/abs/2205.11108), [IEEE DataPort](https://ieee-dataport.org/node/10108) |
| Multi-Crop Disease Dataset (VIT Chennai) | Banana, chilli, radish, groundnut, cauliflower; 30+ classes | 23,000+ images, bounding boxes (YOLO) | Chengalpattu, Kanchipuram, Krishnagiri, Tamil Nadu | CC BY 4.0 (API) | [Mendeley 6243z8r6t6](https://data.mendeley.com/datasets/6243z8r6t6/1) |
| Chili leaf diseases, Krishna basin | Chilli diseases + healthy, growth stages | not stated in summary | Karnataka and Andhra Pradesh, under agricultural experts | CC BY 4.0 (API) | [Mendeley ymt8k9bjkn](https://data.mendeley.com/datasets/ymt8k9bjkn/3) |
| MGLeaf-Disease | Mango and groundnut, 9 classes | 91,438 images | India ("real-time") | CC BY 4.0 (API) | [Mendeley 7m8n4ym4nm](https://data.mendeley.com/datasets/7m8n4ym4nm) |
| FC45DHLPD | 15 crops incl. tomato, potato, maize, rice, chilli, groundnut, cotton; 45 classes | not stated in summary | Rajasthan (MNIT Jaipur, Kota Agriculture University) | CC BY 4.0 (API) | [Mendeley ph9g2cfxwm](https://data.mendeley.com/datasets/ph9g2cfxwm/1) |
| Tomato-Village | Tomato, incl. leaf miner, spotted wilt, nutrient deficiency | 4,000 to 4,525 (sources disagree) | Jodhpur and Jaipur, Rajasthan | **No licence stated** (GitHub API); ask the authors before use | [GitHub](https://github.com/mamta-joshi-gehlot/Tomato-Village) |

### Field images, other countries

| Dataset | Crops and classes | Size (stated) | Where taken | Licence | Link |
|---|---|---|---|---|---|
| Tomato leaf disease, Pakistan | Tomato: early blight, late blight, Septoria, leaf mould, yellow leaf curl, healthy | 7,200 files, but **only about 830 originals**; the rest are augmented copies | Pakistan fields, smartphone, natural light | CC BY 4.0 (API) | [Mendeley 3mbnb82mxd](https://data.mendeley.com/datasets/3mbnb82mxd) |
| Tomato leaf diseases (DIU) | Tomato: 10 diseases + healthy | 2,600+ images | Bangladesh fields, iPhone 11 | CC BY 4.0 (API) | [Mendeley 93h9p62kg4](https://data.mendeley.com/datasets/93h9p62kg4/1) |
| Tomato leaf and fruit (Netrokona) | Tomato: early blight, late blight, leaf curl, healthy (+ fruit classes) | 3,500 images | Bangladesh fields | CC BY 4.0 (API) | [Mendeley swtt5wy2pr](https://data.mendeley.com/datasets/swtt5wy2pr/1) |
| Paddy bacterial, viral and healthy | Paddy | not stated in summary | "real-world conditions" | CC BY 4.0 (API) | [Mendeley 7fcbxmssvv](https://data.mendeley.com/datasets/7fcbxmssvv/3) |
| BananaLSD | Banana: Sigatoka, Cordana, Pestalotiopsis, healthy | 937 raw images | Bangladesh | CC BY 4.0 (API) | [Mendeley 9tb7k297ff](https://data.mendeley.com/datasets/9tb7k297ff) |
| Pota-Toma-To | Potato and tomato: early blight, late blight, healthy | 435 images | not stated | CC BY 4.0 (API) | [Mendeley 354fsxwccb](https://data.mendeley.com/datasets/354fsxwccb/1) |
| FieldPlant | Tomato, maize, cassava; about 30 classes | 5,170 images | Cameroon plantations | Paper: IEEE Access 2023; a Roboflow mirror says CC BY 4.0, **not confirmed at the source** | [paper DOI](https://doi.org/10.1109/ACCESS.2023.3263042) |
| Healthy and diseased maize, Tanzania | Maize: healthy, lethal necrosis, streak virus | 243,539 files, **37 GB** | Tanzania | CC BY 4.0 (API) | [Zenodo 15685236](https://zenodo.org/records/15685236) |

### Already planned

| Dataset | Notes | Licence |
|---|---|---|
| PlantVillage | Lab images, 14 crops, 38 classes | CC0 1.0 (per Meta-Album and a mirror; the original repo does not state it) |
| PlantDoc | Field images, 27 or 28 classes | CC BY 4.0 (repo README) |

### Seen but not usable as-is

| Dataset | Why not |
|---|---|
| PlantWild (18,542 images, 89 classes, in-the-wild) | CC BY-NC-ND 4.0: no derivatives, so training a model we ship is doubtful |
| PlantSeg (11,458 images, 115 classes, lesion masks) | CC BY-NC 4.0 (API): non-commercial. Fine for a student demo, but only if the team accepts that; its lesion masks would be the best way to check our severity heuristic |
| Cassava leaf disease (Kaggle, about 21,400 images, Uganda) | Kaggle competition data; terms not checked. Cassava matters in Salem and Namakkal, so worth a later look |

## Licence obligations

- CC BY 4.0 and CC0 allow training and shipping a model. CC BY needs credit: list every source in MODEL_CARD.md.
- Anything with "no licence stated" or "NC" (non-commercial) stays out of training until the team decides.

## How this changes the split plan

The playbook's rule (split by source, never let near-duplicates cross splits) still holds, but with more sources:

- **train / val**: PlantVillage plus most field sources.
- **test_lab**: held-out PlantVillage.
- **test_field**: at least one whole field source the model never sees in training (PlantDoc is the natural choice), so the field number measures new farms, cameras and lighting rather than photos from the same field as training.
