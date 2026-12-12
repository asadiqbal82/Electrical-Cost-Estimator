# Electrical Cost Estimator (KSA)

**Estimating the cost of a building's electrical works, section by section, at the early design stage, using Machine Learning.**

 **[Live App](https://electrical-cost-estimator-by-asad.streamlit.app/)** · **[Notebook](electrical_cost_estimator.ipynb)**

---

## The Problem

At the concept stage, clients and project managers need an electrical budget long before drawings or a BOQ exist. These early figures usually come from rough rules of thumb (SAR per m²), which ignore what really drives cost: building type, finishing level, lighting style, smart controls and data requirements.

This project asks: **Can a machine learning model give a reliable, section-by-section electrical estimate from a few basic building details?**

As a Mechanical Engineer with 8+ years of project experience in Pakistan, the UAE and Saudi Arabia, I structured the estimate the way a contractor prices it: seven BOQ sections, each driven by its own quantities and rates.

**Scope:** from the SEC meter / MDB onwards. Transformers, generators and MV works are excluded.

---

## Data

| Item | Details |
|---|---|
| Buildings | 3,000 (Villa, Residential, Office, Retail, Hotel, Mixed-use) |
| Cities | Riyadh, Jeddah, Dammam, Makkah, Madinah |
| Inputs | 16: building type, city, area, floors, basements, site area, year, finishing, lighting style, KNX, data requirement, bedrooms, flats, workstations, shops, hotel rooms |
| Outputs | 7 cost sections (SAR) |

| Section | Covers |
|---|---|
| A. Panels & main power | SEC meter, MDB, SMDBs, DBs, sub-main cables |
| B. Lighting | Lighting points, switches, motion sensors, LED strips, KNX points |
| C. Power | Sockets, GFCI sockets, floor boxes, appliance and AC points |
| D. Data & racks | Data points, patch panels, floor and main racks, backbone |
| E. External works | External lighting, external sockets, armoured cable |
| F. Earthing & protection | Earth pits, foundation earthing, lightning protection |
| G. Testing & commissioning | 2.5% of sections A to F |

> **Note:** The dataset is **synthetic**. Each building was priced with quantity rules × unit rates, adjusted for city, finishing level and year, plus random noise to reflect real-world variation. The unit rates are assumptions, so the same pipeline should be retrained on a company's real priced BOQs before practical use.

---

## Key Findings (EDA)

- **Area is the main driver:** correlation between built-up area and total cost is **0.949**.
- **Finishing level matters:** average cost rises from **263 SAR/m²** (Standard) to **359 SAR/m²** (Luxury).
- **The largest section depends on the building type:** panels for villas and residential buildings, power and data for offices, lighting and power for hotels.

![Cost share by section](images/cost_share_by_section.png)

---

## Models

Three models were compared on 600 unseen test buildings (80/20 split, stratified by building type). Each model predicts all seven sections at once; the total is the sum of the sections.

| Model | MAE (SAR) | Total cost MAPE | R² |
|---|---|---|---|
| Linear Regression | 189,930 | 28.0% | 0.975 |
| Random Forest | 165,753 | 7.5% | 0.974 |
| **XGBoost** | **93,528** | **4.3%** | **0.991** |

![Model comparison](images/model_comparison.png)

**Why not Linear Regression?** It assumes cost grows in straight lines. It did well on large buildings but failed on villas (**74.3%** error), and even predicted negative costs for some sections. Tree models learn the rules directly and fix this.

![MAPE by building type](images/mape_by_building_type.png)

---

## Evaluation (XGBoost)

| Check | Result |
|---|---|
| Within ±5% of the actual total | 67.8% of buildings |
| Within ±10% | **94.0%** |
| Within ±15% | 98.5% |
| Average bias | −0.07% (no systematic over- or under-pricing) |
| 5-fold cross-validation (total MAPE) | 4.2%, 4.2%, 4.4%, 4.1%, 4.2% → **4.2% ± 0.1** |

![Error bands](images/error_bands.png)

The cross-validation results are almost identical in every fold, so the 4.3% test result is not a lucky split.

---

## What Drives the Estimate?

![Feature importance](images/feature_importance.png)

The model relies on the same things an estimator would: the number of **workstations, flats and shops** (they set the quantity of power and data points), the **built-up area**, and the **data requirement**.

**Sanity check against a manual BOQ:** a luxury villa in Riyadh (650 m², 3 floors, decorative lighting, full KNX, 6 bedrooms) priced by hand with the same rules came to **283,600 SAR**; the model estimates **288,300 SAR** (+1.7%).

---

## The App

The [Streamlit app](https://electrical-cost-estimator-by-asad.streamlit.app/) lets a user enter the building details on one page and click **Calculate** to see:
- The **estimated total cost** and **cost per m²**, with a ±10% likely range
- A **section-by-section breakdown** (table and chart)
- A **warning** if the building is outside the range the model was trained on
- An **Excel download** of the estimate and the inputs

### Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Tech Stack

Python · Pandas · NumPy · Matplotlib · Seaborn · scikit-learn · XGBoost · Streamlit · openpyxl · Google Colab · GitHub

## Project Structure

```
├── electrical_cost_estimator.ipynb   # Full analysis: data, EDA, models, evaluation
├── app.py                            # Streamlit web app
├── electrical_cost_model.pkl         # Saved model (XGBoost JSON + columns + sections)
├── requirements.txt                  # Python dependencies
└── images/                           # Charts used in this README
```

---

## Limitations & Next Steps

- The data is synthetic and the unit rates are assumptions; the next step is to retrain on real priced BOQs.
- The model is only reliable inside the training ranges (for example, villas of 300–1,200 m²); the app warns outside them.
- Not included: MV works, transformers, generators, ELV systems such as fire alarm and CCTV.
- Future work: add ELV sections, and a confidence range per section instead of a fixed ±10%.

---

## About Me

**Asad Iqbal**, Mechanical Engineer (8+ years in project engineering across Pakistan, UAE and KSA), applying Machine Learning to construction and engineering problems.

**Github Account**: [GitHub](https://github.com/asadiqbal82) · 
 
**Previous Project**: [Project 1: Construction Delay Predictor](https://github.com/asadiqbal82/Construction-Project-Delay-Predictor)
