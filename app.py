from io import BytesIO
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st
from openpyxl.styles import Font
from xgboost import XGBRegressor

st.set_page_config(page_title="Electrical Cost Estimator", page_icon="⚡", layout="wide")


@st.cache_resource
def load_model():
    package = joblib.load(Path(__file__).parent / "electrical_cost_model.pkl")
    model = XGBRegressor()
    model.load_model(bytearray(package["model_json"]))
    return model, package["columns"], package["cost_cols"]


model, columns, cost_cols = load_model()

SECTION_NAMES = {
    "A_panels": "A. Panels & main power",
    "B_lighting": "B. Lighting",
    "C_power": "C. Power (incl. AC points)",
    "D_data": "D. Data & racks",
    "E_external": "E. External works",
    "F_earthing": "F. Earthing & protection",
    "G_testing": "G. Testing & commissioning",
}

# Ranges seen in the training data: (min area, max area, min floors, max floors, max basements)
TYPE_RANGE = {
    "Villa": (300, 1200, 2, 3, 1),
    "Residential": (1500, 12000, 3, 12, 2),
    "Office": (2000, 30000, 3, 20, 3),
    "Retail": (500, 15000, 1, 3, 2),
    "Hotel": (3000, 30000, 4, 20, 3),
    "Mixed-use": (2000, 20000, 3, 12, 2),
}

st.title("⚡ Electrical Cost Estimator (KSA)")
st.write("Estimate the cost of electrical works, section by section, at the early design stage. "
         "Scope starts after the SEC meter / MDB (transformers, generators and MV works excluded).")

# ---------------- Inputs (all on the main page) ----------------
with st.container(border=True):
    st.subheader("1. Building details")
    c1, c2, c3 = st.columns(3)
    building_type = c1.selectbox("Building type", list(TYPE_RANGE))
    a_min, a_max, f_min, f_max, b_max = TYPE_RANGE[building_type]
    city = c2.selectbox("City", ["Riyadh", "Jeddah", "Dammam", "Makkah", "Madinah"])
    year = c3.selectbox("Year of construction", [2025, 2026, 2027, 2028], index=1)

    c1, c2, c3, c4 = st.columns(4)
    area = c1.number_input("Built-up area (m²)", min_value=100, max_value=50000,
                           value=int((a_min + a_max) / 2 // 10 * 10), step=10)
    site_area = c2.number_input("Site / external area (m²)", min_value=0, max_value=50000,
                                value=int(area * 0.5 // 10 * 10), step=10)
    floors = c3.number_input("Floors (above ground)", min_value=1, max_value=30, value=f_min)
    basements = c4.number_input("Basements", min_value=0, max_value=5, value=0)

    st.subheader("2. Specification")
    c1, c2, c3, c4 = st.columns(4)
    finishing = c1.selectbox("Finishing level", ["Standard", "Premium", "Luxury"])
    lighting_style = c2.selectbox("Lighting style", ["Basic", "Spots + LED strips", "Decorative"], index=1)
    knx = c3.selectbox("KNX (smart lighting control)", ["None", "Partial", "Full"])
    data_requirement = c4.selectbox("Data requirement", ["Low", "Medium", "High"], index=1)

    st.subheader("3. Units")
    c1, c2, c3, c4 = st.columns(4)
    bedrooms = flats = workstations = shops = hotel_rooms = 0
    if building_type == "Villa":
        bedrooms = c1.number_input("Bedrooms", min_value=1, max_value=15, value=5)
    if building_type in ("Residential", "Mixed-use"):
        default_flats = area / 120 if building_type == "Residential" else area * 0.7 / 120
        flats = c1.number_input("Flats / apartments", min_value=0, max_value=500, value=int(default_flats))
    if building_type == "Office":
        workstations = c1.number_input("Workstations (desks)", min_value=0, max_value=5000, value=int(area / 12))
    if building_type in ("Retail", "Mixed-use"):
        default_shops = area / 175 if building_type == "Retail" else area * 0.3 / 120
        shops = c2.number_input("Shops", min_value=0, max_value=500, value=int(default_shops))
    if building_type == "Hotel":
        hotel_rooms = c1.number_input("Hotel rooms", min_value=0, max_value=2000, value=int(area / 55))

    # ---------------- Input checks ----------------
    if not (a_min <= area <= a_max) or not (f_min <= floors <= f_max) or basements > b_max:
        st.warning(f"This {building_type.lower()} is outside the range the model was trained on "
                   f"({a_min:,}–{a_max:,} m², {f_min}–{f_max} floors, up to {b_max} basements). "
                   "The estimate may be less reliable.")

    calculate = st.button("Calculate", type="primary", width="stretch")

# ---------------- Calculate ----------------
building = {
    "building_type": building_type, "city": city, "area_m2": area, "floors": floors, "basements": basements,
    "finishing": finishing, "lighting_style": lighting_style, "knx": knx, "data_requirement": data_requirement,
    "year": year, "site_area_m2": site_area,
    "bedrooms": bedrooms, "flats": flats, "workstations": workstations, "shops": shops, "hotel_rooms": hotel_rooms,
}

if calculate:
    row = pd.get_dummies(pd.DataFrame([building]), dtype=int).reindex(columns=columns, fill_value=0)
    st.session_state["result"] = pd.Series(model.predict(row)[0], index=cost_cols).astype(float).clip(lower=0).round(-2)
    st.session_state["inputs"] = building

if "result" not in st.session_state:
    st.stop()

if st.session_state["inputs"] != building:
    st.warning("You have changed the inputs. Click **Calculate** to update the estimate.")

st.header("Estimate")

# ---------------- Results ----------------
pred = st.session_state["result"]
calc_area = st.session_state["inputs"]["area_m2"]
total = pred.sum()

c1, c2 = st.columns(2)
c1.metric("Estimated total cost (SAR)", f"{total:,.0f}")
c2.metric("Cost per m² (SAR)", f"{total / calc_area:,.0f}")
st.write(f"Likely range (±10%): **{round(total * 0.9, -3):,.0f} – {round(total * 1.1, -3):,.0f} SAR**")

table = pd.DataFrame({
    "Section": [SECTION_NAMES[c] for c in cost_cols],
    "Cost (SAR)": pred.values,
    "SAR per m²": (pred.values / calc_area).round(1),
    "Share (%)": (pred.values / total * 100).round(1),
})

st.subheader("Cost by section")
st.dataframe(table.style.format({"Cost (SAR)": "{:,.0f}", "SAR per m²": "{:,.1f}", "Share (%)": "{:.1f}"}),
             hide_index=True, width="stretch")

st.subheader("Cost by section (chart)")
st.bar_chart(table.set_index("Section")["Cost (SAR)"], horizontal=True)


# ---------------- Excel download ----------------
def make_excel(table, inputs, total, area):
    """Build an Excel file with two sheets: the estimate and the building inputs."""
    estimate = table.copy()
    estimate.loc[len(estimate)] = ["TOTAL", total, round(total / area, 1), 100.0]
    details = pd.DataFrame({"Input": [k.replace("_", " ").capitalize() for k in inputs], "Value": list(inputs.values())})

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        estimate.to_excel(writer, sheet_name="Estimate", index=False)
        details.to_excel(writer, sheet_name="Building inputs", index=False)

        sheet = writer.sheets["Estimate"]
        for col, width in zip("ABCD", [32, 16, 14, 12]):
            sheet.column_dimensions[col].width = width
        for row in sheet.iter_rows(min_row=2, min_col=2, max_col=2):
            row[0].number_format = "#,##0"
        for cell in sheet[len(estimate) + 1]:
            cell.font = Font(bold=True)
        writer.sheets["Building inputs"].column_dimensions["A"].width = 22
        writer.sheets["Building inputs"].column_dimensions["B"].width = 20
    return buffer.getvalue()


st.download_button(
    "Download estimate (Excel)",
    data=make_excel(table, st.session_state["inputs"], total, calc_area),
    file_name="electrical_estimate.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

st.caption("Model: XGBoost trained on 3,000 synthetic buildings. On unseen buildings, the average error on the "
           "total cost is about 4.2%, and 94% of estimates were within ±10%. Unit rates in the training data are "
           "assumptions, so this is a learning project and not a substitute for a detailed BOQ.")