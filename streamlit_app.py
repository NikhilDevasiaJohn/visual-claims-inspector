"""
Visual Claims Inspector — Streamlit Test Client
Run with:  streamlit run streamlit_app.py
Requires:  uvicorn app.main:app --reload  (running in another terminal)
"""

import json
import pathlib
import time

import requests
import streamlit as st

# ── Config ────────────────────────────────────────────────────────────────────
API_URL = "http://127.0.0.1:8000"
SAMPLES_DIR = pathlib.Path("data/samples")

PRESET_DATASETS = {
    "🟢 Dataset 1 — Collision (image ↔ doc MATCH)": {
        "image": SAMPLES_DIR / "damage_01_collision.png",
        "document": SAMPLES_DIR / "claim_01_bike_collision.txt",
        "description": "Honda CBR sport bike with severe front fairing and headlight collision damage. Claim document matches the same event. Expect **approved**.",
    },
    "🔴 Dataset 2 — Flood claim (image ↔ doc MATCH)": {
        "image": SAMPLES_DIR / "damage_02_flood.png",
        "document": SAMPLES_DIR / "claim_02_bike_mismatch.txt",
        "description": "Royal Enfield submerged in monsoon floodwater. Claim document alleges **water/flood** damage matching the image. Expect **approved**.",
    },
}

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Visual Claims Inspector",
    page_icon="🔍",
    layout="wide",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.verdict-approved {
    background: linear-gradient(135deg, #0f4c2a, #1a7a45);
    border-left: 5px solid #34d670;
    color: #e8fdf0;
    padding: 1.2rem 1.5rem;
    border-radius: 10px;
    margin-bottom: 1rem;
}
.verdict-flagged {
    background: linear-gradient(135deg, #4c1a0f, #8a3012);
    border-left: 5px solid #ff6b35;
    color: #fff0ec;
    padding: 1.2rem 1.5rem;
    border-radius: 10px;
    margin-bottom: 1rem;
}
.metric-card {
    background: #1e1e2e;
    border: 1px solid #333355;
    border-radius: 10px;
    padding: 1rem 1.2rem;
    text-align: center;
}
.mismatch-major {
    background: #3b1c1c;
    border-left: 4px solid #ff4444;
    padding: 0.6rem 1rem;
    border-radius: 6px;
    margin-bottom: 0.5rem;
}
.mismatch-minor {
    background: #2e2b1a;
    border-left: 4px solid #ffcc00;
    padding: 0.6rem 1rem;
    border-radius: 6px;
    margin-bottom: 0.5rem;
}
.flag-badge {
    display: inline-block;
    background: #3a1f00;
    color: #ffaa44;
    border: 1px solid #ff8800;
    border-radius: 20px;
    padding: 0.2rem 0.8rem;
    font-size: 0.78rem;
    margin: 0.2rem;
}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 🔍 Visual Claims Inspector")
st.markdown("**AI-powered damage photo ↔ claim document verification pipeline**")
st.divider()

# ── Sidebar: server health ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    api_url = st.text_input("API Base URL", value=API_URL)

    st.markdown("---")
    st.markdown("### 🩺 Server Health")
    if st.button("Check API", use_container_width=True):
        try:
            r = requests.get(f"{api_url}/health", timeout=3)
            if r.status_code == 200:
                st.success("✅ API is online")
            else:
                st.error(f"❌ HTTP {r.status_code}")
        except Exception as e:
            st.error(f"❌ Cannot reach API\n{e}")

    st.markdown("---")
    st.markdown("### 📋 How to use")
    st.markdown("""
1. Pick a preset dataset **or** upload your own files
2. Click **Run Inspection**
3. View the AI verdict below
""")
    st.markdown("---")
    st.caption("Requires `uvicorn app.main:app --reload` running")

# ── Input section ─────────────────────────────────────────────────────────────
col_left, col_right = st.columns([1, 1], gap="large")

with col_left:
    st.markdown("### 📁 Input")

    mode = st.radio("Source", ["Use preset dataset", "Upload my own files"], horizontal=True)

    image_bytes = None
    doc_bytes = None
    image_name = "image.jpg"
    doc_name = "claim.txt"
    doc_mime = "text/plain"

    if mode == "Use preset dataset":
        chosen = st.selectbox("Select dataset", list(PRESET_DATASETS.keys()))
        meta = PRESET_DATASETS[chosen]
        st.info(meta["description"])

        img_path: pathlib.Path = meta["image"]
        doc_path: pathlib.Path = meta["document"]

        if img_path.exists() and doc_path.exists():
            image_bytes = img_path.read_bytes()
            doc_bytes = doc_path.read_bytes()
            image_name = img_path.name
            doc_name = doc_path.name
            img_mime = "image/png" if img_path.suffix == ".png" else "image/jpeg"
            st.image(str(img_path), caption="Damage photo", use_container_width=True)
            with st.expander("📄 View claim document"):
                st.text(doc_path.read_text())
        else:
            missing = [str(p) for p in [img_path, doc_path] if not p.exists()]
            st.error(f"Missing files: {', '.join(missing)}")

    else:
        uploaded_img = st.file_uploader(
            "Damage photo", type=["jpg", "jpeg", "png", "webp"],
            help="Upload the damage/defect photograph"
        )
        uploaded_doc = st.file_uploader(
            "Claim document", type=["pdf", "txt"],
            help="Upload the insurance claim document (PDF or plain text)"
        )
        if uploaded_img:
            image_bytes = uploaded_img.read()
            image_name = uploaded_img.name
            st.image(image_bytes, caption="Uploaded photo", use_container_width=True)
        if uploaded_doc:
            doc_bytes = uploaded_doc.read()
            doc_name = uploaded_doc.name
            doc_mime = "application/pdf" if uploaded_doc.name.endswith(".pdf") else "text/plain"

    run_btn = st.button(
        "🚀 Run Inspection",
        use_container_width=True,
        type="primary",
        disabled=(image_bytes is None or doc_bytes is None),
    )

# ── Results section ───────────────────────────────────────────────────────────
with col_right:
    st.markdown("### 📊 Verdict")

    if run_btn and image_bytes and doc_bytes:
        with st.spinner("🔄 Running AI pipeline (vision → document → reconciliation → decision)…"):
            t0 = time.perf_counter()
            try:
                img_mime = locals().get("img_mime", "image/jpeg")
                response = requests.post(
                    f"{api_url}/inspect-claim",
                    files={
                        "image_file": (image_name, image_bytes, img_mime),
                        "document_file": (doc_name, doc_bytes, doc_mime),
                    },
                    timeout=120,
                )
                latency = round(time.perf_counter() - t0, 2)

                if response.status_code == 200:
                    data = response.json()

                    # ── Verdict banner ──────────────────────────────────────
                    status = data["status"]
                    confidence = data["confidence"]
                    if status == "approved":
                        st.markdown(f"""
<div class="verdict-approved">
  <h2 style="margin:0">✅ APPROVED</h2>
  <p style="margin:0.3rem 0 0">Confidence: <strong>{confidence:.0%}</strong></p>
</div>
""", unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
<div class="verdict-flagged">
  <h2 style="margin:0">🚩 FLAGGED FOR REVIEW</h2>
  <p style="margin:0.3rem 0 0">Confidence: <strong>{confidence:.0%}</strong></p>
</div>
""", unsafe_allow_html=True)

                    # ── Metrics row ─────────────────────────────────────────
                    m1, m2, m3 = st.columns(3)
                    m1.metric("⏱ Latency", f"{latency}s")
                    m2.metric("💵 Cost", f"${data['estimated_cost_usd']:.5f}")
                    total_tokens = sum(
                        v.get("input", 0) + v.get("output", 0)
                        for v in data["tokens_used"].values()
                    )
                    m3.metric("🪙 Tokens", f"{total_tokens:,}")

                    # ── Reasoning ───────────────────────────────────────────
                    st.markdown("#### 🧠 Reasoning")
                    st.markdown(f"> {data['reasoning']}")

                    # ── Alignment ───────────────────────────────────────────
                    alignment = data["overall_alignment"]
                    align_icon = {"strong": "🟢", "partial": "🟡", "weak": "🔴"}.get(alignment, "⚪")
                    st.markdown(f"**Overall Alignment:** {align_icon} `{alignment.upper()}`")
                    st.markdown(f"**Agreement Summary:** {data['agreement_summary']}")

                    # ── Flags ───────────────────────────────────────────────
                    if data["flags"]:
                        st.markdown("#### 🚩 Flags")
                        flags_html = "".join(f'<span class="flag-badge">⚠ {f}</span>' for f in data["flags"])
                        st.markdown(flags_html, unsafe_allow_html=True)

                    # ── Mismatches ──────────────────────────────────────────
                    if data["mismatches"]:
                        st.markdown(f"#### ❌ Mismatches ({len(data['mismatches'])} found)")
                        for m in data["mismatches"]:
                            css = "mismatch-major" if m["severity"] == "major" else "mismatch-minor"
                            icon = "🔴" if m["severity"] == "major" else "🟡"
                            st.markdown(f"""
<div class="{css}">
  <strong>{icon} {m['field']}</strong><br>
  📷 Image says: <em>{m['image_says']}</em><br>
  📄 Document says: <em>{m['document_says']}</em>
</div>
""", unsafe_allow_html=True)
                    else:
                        st.success("✅ No mismatches detected")

                    # ── Token breakdown ─────────────────────────────────────
                    with st.expander("🪙 Token breakdown"):
                        for agent, toks in data["tokens_used"].items():
                            st.markdown(f"**{agent}** — input: `{toks.get('input',0):,}` / output: `{toks.get('output',0):,}`")

                    # ── Raw JSON ────────────────────────────────────────────
                    with st.expander("🔧 Raw API response"):
                        st.json(data)

                else:
                    st.error(f"API error {response.status_code}")
                    st.code(response.text)

            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to API. Make sure `uvicorn app.main:app --reload` is running.")
            except Exception as e:
                st.error(f"Unexpected error: {e}")

    else:
        st.markdown("""
<div style="background:#1a1a2e;border:2px dashed #333;border-radius:12px;
            padding:3rem;text-align:center;color:#666;margin-top:1rem">
  <h3 style="color:#444">Select a dataset and click<br>🚀 Run Inspection</h3>
  <p>Results will appear here</p>
</div>
""", unsafe_allow_html=True)
