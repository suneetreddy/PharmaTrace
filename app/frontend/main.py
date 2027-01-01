from datetime import date, timedelta
import json
import pandas as pd
import streamlit as st
from pharmatrace import __version__
from database.connection import initialize, Session
from database.seed import seed
from database.models import Manufacturer, Medicine, Batch, Verification
from app.services import Services
from app.schemas import ManufacturerInput, MedicineInput, BatchInput
from core.images import preprocess, MAX_BYTES

st.set_page_config(page_title="PharmaTrace", page_icon="✚", layout="wide")
initialize()
svc = Services()
st.markdown("""
<style>
.stApp {background:#f5f8fa;color:#17334a}
[data-testid="stSidebar"] {background:#e7f0f2}
.brand {background:#12344a;color:white;padding:20px;border-radius:14px;margin-bottom:18px}
.brand strong {font-size:24px;letter-spacing:.5px}
.brand small {display:block;color:#9de0dc;margin-top:5px}
[data-testid="stMetric"] {background:white;border:1px solid #d4e2e7;border-radius:12px;padding:16px}
h1,h2,h3 {color:#12344a}
</style>
""", unsafe_allow_html=True)
st.sidebar.markdown('<div class="brand"><strong>✚ PharmaTrace</strong><small>Verification workspace · Phase 1</small></div>', unsafe_allow_html=True)
page = st.sidebar.radio("Workspace", ["Dashboard", "Verify Medicine", "Medicine Registry", "Manufacturers", "Batch Management", "Verification History", "About"])
st.sidebar.caption(f"Version {__version__} · Research use")


def run_action(fn):
    try:
        result = fn()
        st.success("Saved successfully.")
        return result
    except (ValueError, LookupError) as exc:
        st.error(str(exc))


def table(rows):
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No matching records.")


if page == "Dashboard":
    st.title("Verification dashboard")
    st.caption("Live overview of the local pharmaceutical registry.")
    stats = svc.dashboard()
    for col, key, label in zip(st.columns(5), ["medicines", "manufacturers", "batches", "attempts", "suspicious"],
                               ["Medicines", "Manufacturers", "Batches", "Verifications", "Suspicious"]):
        col.metric(label, stats[key])
    a, b = st.columns(2)
    with a:
        st.subheader("Verification outcomes")
        if stats["outcomes"]:
            st.bar_chart(pd.Series(stats["outcomes"], name="Count"))
        else:
            st.info("No verification activity yet.")
    with b:
        st.subheader("Batch expiry")
        st.metric("Expired batches", stats["expired_batches"])
        st.metric("Expiring within 30 days", stats["expiring_batches"])
    st.subheader("Recent activity")
    table(svc.list(Verification)[:10])
    if st.button("Load fictional demonstration data"):
        from database.seed import generate_images
        seed(Session)
        generate_images()
        st.rerun()
elif page == "Verify Medicine":
    st.title("Verify medicine")
    st.info("Results compare submitted details with the local registry. They cannot establish authenticity or medical safety.")
    image = st.file_uploader("Packaging image", type=["png", "jpg", "jpeg"])
    data = image.getvalue() if image else None
    if data:
        try:
            original, processed, quality, _ = preprocess(data)
            a, b = st.columns(2)
            a.image(original, caption="Original")
            b.image(processed, caption="Processed")
            st.caption(f"Image quality measurements: {quality}")
        except ValueError as exc:
            st.error(str(exc))
            st.stop()
    with st.form("verify"):
        medicine = st.text_input("Medicine name")
        manufacturer = st.text_input("Manufacturer name")
        batch = st.text_input("Batch number")
        manufactured = st.date_input("Manufacturing date", value=None)
        expires = st.date_input("Expiry date", value=None)
        submitted = st.form_submit_button("Run verification")
    if submitted:
        with st.spinner("Comparing registry records"):
            try:
                result = svc.verify(dict(medicine=medicine, manufacturer=manufacturer, batch=batch,
                                         manufactured=manufactured, expires=expires), data)
                st.subheader(result.outcome)
                st.write(f"Verification #{result.verification_id}")
                for finding in result.findings:
                    st.write(f"**{finding['code']}** — {finding['evidence']}")
                if result.missing:
                    st.warning("Missing: " + ", ".join(result.missing))
            except ValueError as exc:
                st.error(str(exc))
elif page == "Manufacturers":
    st.title("Manufacturers")
    q = st.text_input("Search manufacturers")
    rows = svc.list(Manufacturer, q)
    table(rows)
    if rows:
        ident = st.selectbox("Associated medicines", [r["id"] for r in rows], format_func=lambda i: next(r["name"] for r in rows if r["id"] == i))
        table(svc.list(Medicine, manufacturer_id=ident))
    with st.form("maker"):
        code = st.text_input("Manufacturer identifier")
        name = st.text_input("Name")
        address = st.text_input("Address")
        if st.form_submit_button("Register manufacturer"):
            run_action(lambda: svc.create(Manufacturer, ManufacturerInput(code=code, name=name, address=address).model_dump()))
elif page == "Medicine Registry":
    st.title("Medicine registry")
    makers = svc.list(Manufacturer)
    names = {r["id"]: r["name"] for r in makers}
    q = st.text_input("Search medicine")
    maker = st.selectbox("Manufacturer filter", [None, *names], format_func=lambda i: names.get(i, "All"))
    rows = svc.list(Medicine, q, manufacturer_id=maker)
    table(rows)
    if not makers:
        st.info("Register a manufacturer first.")
    else:
        with st.form("medicine"):
            name = st.text_input("Medicine name")
            manufacturer_id = st.selectbox("Manufacturer", list(names), format_func=names.get)
            strength = st.text_input("Strength")
            form = st.text_input("Form")
            if st.form_submit_button("Add medicine"):
                run_action(lambda: svc.create(Medicine, MedicineInput(name=name, manufacturer_id=manufacturer_id, strength=strength, form=form).model_dump()))
    if rows:
        by_id = {r["id"]: r for r in rows}
        ident = st.selectbox("Medicine details", list(by_id), format_func=lambda i: by_id[i]["name"])
        r = by_id[ident]
        st.json(r)
        with st.form("edit"):
            name = st.text_input("Edit name", value=r["name"])
            strength = st.text_input("Edit strength", value=r["strength"])
            form = st.text_input("Edit form", value=r["form"])
            if st.form_submit_button("Save changes"):
                run_action(lambda: svc.update_medicine(ident, MedicineInput(name=name, strength=strength, form=form, manufacturer_id=r["manufacturer_id"]).model_dump()))
        confirmed = st.checkbox("Confirm deletion of selected medicine")
        if st.button("Delete medicine", disabled=not confirmed):
            run_action(lambda: svc.delete_medicine(ident))
elif page == "Batch Management":
    st.title("Batch management")
    q = st.text_input("Search batch number")
    status = st.selectbox("Status filter", [None, "active", "recalled", "inactive"], format_func=lambda x: x or "All")
    table(svc.list(Batch, q, status=status))
    meds = {r["id"]: r["name"] for r in svc.list(Medicine)}
    if meds:
        with st.form("batch"):
            mid = st.selectbox("Medicine", list(meds), format_func=meds.get)
            number = st.text_input("Batch number")
            manufactured = st.date_input("Manufactured", date.today())
            expires = st.date_input("Expires", date.today() + timedelta(days=365))
            quantity = st.number_input("Quantity", min_value=0, step=1)
            status = st.selectbox("Batch status", ["active", "recalled", "inactive"])
            if st.form_submit_button("Register batch"):
                run_action(lambda: svc.create(Batch, BatchInput(medicine_id=mid, number=number, manufactured=manufactured, expires=expires, quantity=quantity, status=status).model_dump()))
    else:
        st.info("Register a medicine first.")
elif page == "Verification History":
    st.title("Verification history")
    q = st.text_input("Search medicine")
    outcome = st.selectbox("Outcome", [None, "Registry match", "Suspicious inconsistencies", "Insufficient information", "Expired product"], format_func=lambda x: x or "All")
    rows = svc.list(Verification, q, outcome=outcome)
    table(rows)
    if rows:
        st.download_button("Export CSV", pd.DataFrame(rows).to_csv(index=False), "verifications.csv", "text/csv")
        records = {r["id"]: r for r in rows}
        ident = st.selectbox("Evidence for verification", list(records))
        st.json(json.loads(records[ident]["evidence"]))
else:
    st.title("About PharmaTrace")
    st.write(f"Version {__version__} · Phase 1")
    st.write("PharmaTrace is a research prototype for comparing medicine packaging details against a local registry.")
    st.write("Built with Streamlit, FastAPI, SQLAlchemy, SQLite, Pillow and OpenCV.")
    st.warning("Educational use only. No OCR, trained models, external registry validation or medical safety determination is available.")
