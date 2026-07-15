import streamlit as st
import pdfplumber
import re
import json
from datetime import datetime

# Configure Streamlit page
st.set_page_config(
    page_title="OsteoAdvisor",
    page_icon="🦴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main { padding: 2rem; }
    .stTabs [data-baseweb="tab-list"] button { font-size: 16px; }
    .warning-box { background-color: #fff3cd; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #ffc107; }
    .info-box { background-color: #d1ecf1; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #17a2b8; }
    .success-box { background-color: #d4edda; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #28a745; }
    </style>
    """, unsafe_allow_html=True)

# Title and description
st.title("🦴 OsteoAdvisor")
st.subheader("Personalized Osteoporosis Medication Guidance")

# Medical Disclaimer
with st.container():
    st.markdown("""
    <div class="warning-box">
    <strong>⚠️ Medical Disclaimer:</strong> OsteoAdvisor provides educational information only and is NOT a substitute for professional medical advice.
    Always consult your healthcare provider (physician, rheumatologist, or bone specialist) before making medication decisions.
    This tool analyzes DEXA scan data to suggest common treatment options—your doctor will determine the best plan based on your complete medical history,
    other medications, and individual risk factors.
    </div>
    """, unsafe_allow_html=True)

# Medication Database
MEDICATIONS = {
    "Bisphosphonates": {
        "examples": ["Alendronate (Fosamax)", "Risedronate (Actonel)", "Zoledronic Acid (Reclast)"],
        "indication": "First-line treatment for osteoporosis",
        "mechanism": "Slows bone loss, increases bone density",
        "common_side_effects": [
            "Upset stomach, heartburn, or esophageal irritation",
            "Jaw pain (osteonecrosis of the jaw - rare)",
            "Atypical fractures (very rare)",
            "Muscle or bone pain"
        ],
        "important_warnings": [
            "Must be taken on empty stomach with full glass of water",
            "Must remain upright for 30 minutes after taking",
            "Avoid lying down after administration",
            "May cause severe esophageal irritation"
        ],
        "dosage": "Daily, weekly, or monthly (varies by type)",
        "cost_estimate": "~$50-150/month (often covered by insurance)"
    },
    "Denosumab": {
        "examples": ["Prolia"],
        "indication": "For postmenopausal women with osteoporosis",
        "mechanism": "Monoclonal antibody that inhibits bone resorption",
        "common_side_effects": [
            "Back pain",
            "Pain in arms/legs",
            "Muscle pain",
            "Cholesterol elevation"
        ],
        "important_warnings": [
            "Requires regular injections (every 6 months)",
            "Must have adequate calcium and vitamin D",
            "Risk of low blood calcium if deficient in calcium/vitamin D",
            "Cannot stop abruptly without medical guidance"
        ],
        "dosage": "Injection every 6 months",
        "cost_estimate": "~$500-800/dose (often covered by insurance)"
    },
    "Hormone Replacement Therapy (HRT)": {
        "examples": ["Estrogen, Estrogen + Progestin combinations"],
        "indication": "For postmenopausal women (especially early menopause)",
        "mechanism": "Estrogen preserves bone density",
        "common_side_effects": [
            "Breast tenderness",
            "Bloating or weight gain",
            "Headaches",
            "Nausea"
        ],
        "important_warnings": [
            "Increased risk of blood clots",
            "Slightly increased breast cancer risk with long-term use",
            "Increased stroke risk in older women",
            "Not suitable for women with history of breast cancer"
        ],
        "dosage": "Varies (patch, pill, cream)",
        "cost_estimate": "~$30-100/month"
    },
    "Selective Estrogen Receptor Modulators (SERMs)": {
        "examples": ["Raloxifene (Evista)"],
        "indication": "For postmenopausal women who cannot tolerate other treatments",
        "mechanism": "Acts like estrogen on bones, not on breast/uterus",
        "common_side_effects": [
            "Hot flashes",
            "Leg cramps",
            "Flu-like symptoms"
        ],
        "important_warnings": [
            "Increased risk of blood clots (similar to HRT)",
            "Not effective for spine fractures in some studies",
            "Must be discontinued before prolonged immobility"
        ],
        "dosage": "Once daily pill",
        "cost_estimate": "~$50-100/month"
    },
    "Teriparatide": {
        "examples": ["Forteo"],
        "indication": "For severe osteoporosis or when other treatments fail",
        "mechanism": "Recombinant parathyroid hormone—stimulates bone formation",
        "common_side_effects": [
            "Dizziness or light-headedness",
            "Nausea",
            "Leg cramps",
            "Injection site reactions"
        ],
        "important_warnings": [
            "Risk of osteosarcoma (bone cancer) in animal studies—use limited to 2 years",
            "Cannot be used in patients with bone cancer history",
            "May cause hypercalcemia (high blood calcium)",
            "Requires daily injections"
        ],
        "dosage": "Daily subcutaneous injection for up to 2 years",
        "cost_estimate": "~$600-1000/month (expensive; often requires insurance approval)"
    }
}

# WHO T-Score Classification
def classify_severity(t_score):
    """Classify bone density based on WHO T-score criteria"""
    if t_score >= -1.0:
        return "Normal", "🟢"
    elif -2.5 < t_score < -1.0:
        return "Osteopenia (Low Bone Mass)", "🟡"
    else:  # t_score <= -2.5
        return "Osteoporosis", "🔴"

def get_medication_recommendations(t_score, location):
    """Get medication recommendations based on T-score"""
    severity, _ = classify_severity(t_score)

    if severity == "Normal":
        return ["Lifestyle modifications (calcium, vitamin D, exercise)", "Regular monitoring"]
    elif severity == "Osteopenia (Low Bone Mass)":
        return ["Lifestyle modifications", "Consider Bisphosphonates if high fracture risk"]
    else:  # Osteoporosis
        return ["Bisphosphonates (first-line)", "Denosumab (alternative)",
                "HRT (if suitable)", "Teriparatide (if severe)"]

def extract_dexa_metrics(pdf_text):
    """Extract DEXA scan metrics from PDF text"""
    metrics = {}

    # Extract T-scores using regex
    t_score_pattern = r"T-score[:\s]+(-?\d+\.?\d*)"
    t_scores = re.findall(t_score_pattern, pdf_text, re.IGNORECASE)

    # Extract BMD values
    bmd_pattern = r"BMD[:\s]+(\d+\.?\d*)\s*g/cm"
    bmds = re.findall(bmd_pattern, pdf_text, re.IGNORECASE)

    # Extract specific regions
    regions = ["LUMBAR SPINE", "TOTAL HIP", "FEMORAL NECK", "FOREARM", "1/3 RADIUS"]
    locations = {}

    for region in regions:
        if region in pdf_text.upper():
            # Find T-score for this region
            region_section = re.search(rf"{region}.*?(?=\n[A-Z]|\Z)", pdf_text, re.IGNORECASE | re.DOTALL)
            if region_section:
                t_score_match = re.search(r"T-score[:\s]+(-?\d+\.?\d*)", region_section.group())
                bmd_match = re.search(r"BMD[:\s]+(\d+\.?\d*)", region_section.group())

                if t_score_match:
                    locations[region] = {
                        "t_score": float(t_score_match.group(1)),
                        "bmd": float(bmd_match.group(1)) if bmd_match else None
                    }

    return locations

# Sidebar for navigation
with st.sidebar:
    st.markdown("### 📋 Navigation")
    page = st.radio("Select a page:", ["Upload & Analyze", "Medication Info", "FAQ"])

if page == "Upload & Analyze":
    st.markdown("---")

    # File upload
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("📁 Step 1: Upload Your DEXA Report")
        uploaded_file = st.file_uploader("Upload your DEXA scan PDF", type=["pdf"])

    if uploaded_file:
        st.success("✅ PDF uploaded successfully!")

        # Extract text from PDF
        try:
            pdf_text = ""
            with pdfplumber.open(uploaded_file) as pdf:
                for page in pdf.pages:
                    pdf_text += page.extract_text() or ""

            # Extract DEXA metrics
            metrics = extract_dexa_metrics(pdf_text)

            if metrics:
                st.markdown("---")
                st.subheader("📊 Step 2: Your DEXA Results")

                # Display results in a structured format
                results_data = []
                worst_t_score = 0
                worst_severity = "Normal"

                for location, data in metrics.items():
                    t_score = data["t_score"]
                    bmd = data["bmd"]
                    severity, emoji = classify_severity(t_score)

                    results_data.append({
                        "Location": location,
                        "BMD (g/cm²)": f"{bmd:.3f}" if bmd else "N/A",
                        "T-Score": t_score,
                        "Classification": f"{emoji} {severity}"
                    })

                    # Track worst classification
                    if t_score < worst_t_score:
                        worst_t_score = t_score
                        worst_severity = severity

                # Display table
                st.dataframe(results_data, use_container_width=True)

                st.markdown("---")
                st.subheader("💊 Step 3: Personalized Medication Recommendations")

                # Show overall diagnosis
                overall_emoji = classify_severity(worst_t_score)[1]
                st.markdown(f"""
                <div class="info-box">
                <strong>Overall Classification:</strong> {overall_emoji} <strong>{worst_severity}</strong>
                <br><br>
                Based on your DEXA results, here are medication options your doctor might consider:
                </div>
                """, unsafe_allow_html=True)

                # Get recommendations
                recommendations = get_medication_recommendations(worst_t_score, "")

                # Display medication tabs
                tabs = st.tabs(recommendations)

                for i, med_class in enumerate(recommendations):
                    with tabs[i]:
                        if med_class in MEDICATIONS:
                            med_info = MEDICATIONS[med_class]

                            st.markdown(f"### {med_class}")

                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown(f"**Examples:** {', '.join(med_info['examples'])}")
                                st.markdown(f"**Mechanism:** {med_info['mechanism']}")
                                st.markdown(f"**Dosage:** {med_info['dosage']}")

                            with col2:
                                st.markdown(f"**Cost:** {med_info['cost_estimate']}")
                                st.markdown(f"**Indication:** {med_info['indication']}")

                            st.markdown("#### ⚠️ Common Side Effects:")
                            for side_effect in med_info['common_side_effects']:
                                st.markdown(f"- {side_effect}")

                            st.markdown("#### 🚨 Important Warnings:")
                            for warning in med_info['important_warnings']:
                                st.markdown(f"- {warning}")
                        else:
                            st.info(f"**{med_class}** - Consult your doctor for specific details.")

                st.markdown("---")
                st.markdown("""
                <div class="success-box">
                <strong>Next Steps:</strong>
                <br>1. Review this report with your healthcare provider
                <br>2. Discuss your medical history and other medications
                <br>3. Consider your preferences and lifestyle
                <br>4. Make an informed decision together with your doctor
                </div>
                """, unsafe_allow_html=True)

            else:
                st.error("⚠️ Could not extract DEXA metrics from the PDF. Please ensure the file contains T-scores and BMD values.")
                st.text("Extracted text:")
                st.text(pdf_text[:500])

        except Exception as e:
            st.error(f"❌ Error processing PDF: {str(e)}")

    else:
        st.info("👆 Upload a DEXA scan PDF to get started")

        # Show sample report info
        with st.expander("📚 About DEXA Scans"):
            st.markdown("""
            **DEXA (Dual-Energy X-ray Absorptiometry)** is the gold standard test for measuring bone density.

            **What it measures:**
            - **T-Score**: Compares your bone density to a healthy young adult
            - **BMD**: Bone Mineral Density in g/cm²

            **Common measurement sites:**
            - Lumbar Spine (L1-L4)
            - Hip (femoral neck, total hip)
            - Forearm (1/3 radius)

            **Classification (WHO):**
            - 🟢 Normal: T-score ≥ -1.0
            - 🟡 Osteopenia: T-score -1.0 to -2.5
            - 🔴 Osteoporosis: T-score ≤ -2.5
            """)

elif page == "Medication Info":
    st.subheader("💊 Osteoporosis Medications Explained")
    st.markdown("Detailed information about common osteoporosis treatments")

    st.markdown("---")

    selected_med = st.selectbox("Select a medication class:", list(MEDICATIONS.keys()))

    if selected_med:
        med_info = MEDICATIONS[selected_med]

        col1, col2 = st.columns([1, 1])

        with col1:
            st.markdown(f"### {selected_med}")
            st.markdown(f"**Examples:** {', '.join(med_info['examples'])}")
            st.markdown(f"**Indication:** {med_info['indication']}")
            st.markdown(f"**Mechanism of Action:**")
            st.markdown(f"> {med_info['mechanism']}")

        with col2:
            st.markdown(f"**Dosage:** {med_info['dosage']}")
            st.markdown(f"**Estimated Cost:** {med_info['cost_estimate']}")

        st.markdown("---")

        st.markdown("#### Common Side Effects:")
        for side_effect in med_info['common_side_effects']:
            st.markdown(f"- {side_effect}")

        st.markdown("#### Important Warnings & Considerations:")
        for warning in med_info['important_warnings']:
            st.markdown(f"- {warning}")

else:  # FAQ
    st.subheader("❓ Frequently Asked Questions")

    with st.expander("What is osteoporosis?"):
        st.markdown("""
        Osteoporosis means "porous bones." It's a condition where bones become weak and brittle,
        increasing the risk of fractures. It develops slowly and is often called a "silent disease"
        because bone loss occurs without symptoms.
        """)

    with st.expander("What causes osteoporosis?"):
        st.markdown("""
        Common causes include:
        - **Age & Menopause**: Estrogen levels drop, accelerating bone loss
        - **Low calcium/vitamin D**: Essential minerals for bone health
        - **Sedentary lifestyle**: Lack of weight-bearing exercise
        - **Family history**: Genetics play a role
        - **Medications**: Some drugs like corticosteroids weaken bones
        - **Smoking & alcohol**: Both increase bone loss
        """)

    with st.expander("What's the difference between osteoporosis and osteopenia?"):
        st.markdown("""
        - **Osteopenia**: Low bone density (T-score -1.0 to -2.5) — earlier stage, higher chance to reverse
        - **Osteoporosis**: Severe bone loss (T-score ≤ -2.5) — requires treatment to prevent fractures

        Think of osteopenia as a warning sign that intervention now can prevent osteoporosis later.
        """)

    with st.expander("How do I strengthen my bones naturally?"):
        st.markdown("""
        1. **Calcium intake**: 1000-1200mg daily from dairy, leafy greens, fortified foods
        2. **Vitamin D**: 600-800 IU daily (sunlight exposure, supplements, fatty fish)
        3. **Weight-bearing exercise**: Walking, jogging, dancing, weight training 30+ min/day
        4. **Avoid smoking & limit alcohol**: Both accelerate bone loss
        5. **Protein**: Adequate protein supports bone structure
        6. **Regular DEXA scans**: Monitor bone density changes
        """)

    with st.expander("What are the risks of osteoporosis?"):
        st.markdown("""
        - **Fractures**: Even minor falls can cause serious breaks (hip, wrist, spine)
        - **Height loss**: Vertebral fractures can compress the spine
        - **Disability**: Fractures can limit mobility and independence
        - **Pain & deformity**: Chronic pain from spine fractures
        - **Mortality**: Hip fractures significantly increase death risk in elderly
        """)

    with st.expander("When should I start osteoporosis treatment?"):
        st.markdown("""
        Treatment depends on:
        1. **T-score**: Generally if T-score < -2.5
        2. **Fracture history**: Even with osteopenia, previous fracture may warrant treatment
        3. **Age & risk factors**: Older age, smoking, family history increase risk
        4. **FRAX score**: 10-year fracture risk calculator (your doctor can calculate this)

        **Consult your doctor** — they'll use all this information to decide if medication is right for you.
        """)

    with st.expander("Can I reverse osteoporosis?"):
        st.markdown("""
        Osteoporosis is difficult to reverse completely, but medications and lifestyle changes can:
        - **Stop bone loss progression**
        - **Increase bone density** slightly
        - **Reduce fracture risk** significantly

        Early intervention (at osteopenia stage) is more likely to prevent full osteoporosis development.
        """)

st.markdown("---")
st.markdown("""
<div class="info-box">
<strong>Questions or Concerns?</strong> Always discuss results with your healthcare provider.
OsteoAdvisor is an educational tool to help you prepare for those conversations.
</div>
""", unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<small>
🦴 OsteoAdvisor v1.0 | Educational Tool Only | Not a Medical Device |
Always consult healthcare professionals | Data processed locally | No data stored
</small>
""", unsafe_allow_html=True)
