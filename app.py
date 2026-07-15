import streamlit as st
import pdfplumber
import re
import json
from datetime import datetime

# Configure Streamlit page
st.set_page_config(
    page_title="OsteoAdvisor",
    page_icon="🦴",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS
st.markdown("""
    <style>
    .main { padding: 2rem; max-width: 900px; margin: 0 auto; }
    .step-indicator { text-align: center; font-size: 18px; font-weight: bold; margin: 2rem 0 1rem 0; }
    .step-active { color: #1f77b4; }
    .step-inactive { color: #ccc; }
    .warning-box { background-color: #fff3cd; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #ffc107; margin: 1rem 0; }
    .info-box { background-color: #d1ecf1; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #17a2b8; margin: 1rem 0; }
    .success-box { background-color: #d4edda; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #28a745; margin: 1rem 0; }
    .results-table { margin: 1.5rem 0; }
    </style>
    """, unsafe_allow_html=True)

# Initialize session state for multi-step form
if "step" not in st.session_state:
    st.session_state.step = 1
if "show_upload" not in st.session_state:
    st.session_state.show_upload = False
if "uploaded_file" not in st.session_state:
    st.session_state.uploaded_file = None
if "metrics" not in st.session_state:
    st.session_state.metrics = None
if "pdf_text" not in st.session_state:
    st.session_state.pdf_text = None

# Title and description
st.title("🦴 OsteoAdvisor")
st.subheader("Understand Your DEXA Results & Explore Treatment Options")

# Medication Database
MEDICATIONS = {
    "Bisphosphonates": {
        "examples": ["Alendronate (Fosamax)", "Risedronate (Actonel)"],
        "indication": "First-line treatment for osteoporosis - most commonly prescribed",
        "mechanism": "Slows bone loss by inhibiting bone-resorbing cells (osteoclasts), increases bone density over time",
        "common_side_effects": [
            "Upset stomach, heartburn, or esophageal irritation",
            "Jaw pain (osteonecrosis of the jaw - rare, <1 per 100,000)",
            "Atypical femur fractures (very rare with long-term use)",
            "Muscle or bone pain",
            "Difficulty swallowing"
        ],
        "important_warnings": [
            "Must be taken on empty stomach with full glass of water",
            "Must remain upright for 30 minutes after taking",
            "Avoid lying down after administration",
            "May cause severe esophageal irritation in some patients",
            "Do not use if you have difficulty swallowing or esophageal problems",
            "Requires adequate calcium and vitamin D"
        ],
        "dosage": "Once weekly (most common) - take every Monday, for example",
        "cost_estimate": "~$50-150/month (usually covered by insurance)"
    },
    "Zoledronic Acid (Yearly IV Infusion)": {
        "examples": ["Zoledronic Acid (Reclast)"],
        "indication": "Osteoporosis treatment for patients who prefer annual dosing",
        "mechanism": "Potent bisphosphonate administered as IV infusion - slows bone resorption",
        "common_side_effects": [
            "Flu-like symptoms (fever, chills, bone/muscle pain) - usually temporary",
            "Nausea and vomiting",
            "Headache",
            "Fatigue lasting 24-72 hours after infusion"
        ],
        "important_warnings": [
            "Single 15-minute IV infusion once yearly",
            "Requires adequate hydration before infusion",
            "Flu-like symptoms peak 1-3 days after infusion",
            "Rare risk of jaw problems and atypical fractures",
            "Not for patients with severe kidney disease",
            "May need to delay dental procedures"
        ],
        "dosage": "Single 5mg IV infusion once per year (about 15-30 minutes)",
        "cost_estimate": "~$1,500-2,500/year per infusion (often covered by insurance)"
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
        "examples": ["Forteo (teriparatide)"],
        "indication": "Severe osteoporosis or when other treatments fail - not first-line",
        "mechanism": "Recombinant parathyroid hormone that stimulates new bone formation (anabolic agent)",
        "common_side_effects": [
            "Dizziness or light-headedness (especially after injection)",
            "Nausea",
            "Leg cramps",
            "Injection site reactions (pain, redness, swelling)",
            "Headaches"
        ],
        "important_warnings": [
            "Limited to 2-year maximum treatment duration",
            "Risk of osteosarcoma (bone cancer) observed in animal studies - human risk unclear but monitored",
            "Cannot be used in patients with bone or skeletal cancer history",
            "May cause temporary high blood calcium",
            "Not recommended if you cannot self-inject daily",
            "Requires baseline bone imaging before starting"
        ],
        "dosage": "Daily self-administered subcutaneous injection (pen device) - max 2 years of use",
        "cost_estimate": "~$600-1,200/month (expensive; usually requires insurance pre-approval)"
    }
}

def display_step_indicator(current_step):
    """Display progress indicator for 3-step process"""
    steps = ["📁 Upload", "⚙️ Process", "💊 Results"]
    indicator = " → ".join([
        f"<span class='step-active'>{steps[i]}</span>" if i < current_step else
        f"<span class='step-inactive'>{steps[i]}</span>"
        for i in range(3)
    ])
    st.markdown(f"<div class='step-indicator'>{indicator}</div>", unsafe_allow_html=True)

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

# ===== STEP 1: INTRO & UPLOAD =====
if st.session_state.step == 1:

    # STEP 1A: INTRO SCREEN
    if not st.session_state.show_upload:
        st.markdown("""
        ## Just Got Your DEXA Results?

        If you're reading this, you may have just learned you have **osteoporosis or low bone density**.
        That can feel scary or overwhelming — but the good news is that it's very manageable with the right treatment.

        ### What is OsteoAdvisor?

        Think of this as your **personal guide to understanding your results**. Here's what happens:

        1. **📁 Upload** — You share your DEXA scan (just a PDF)
        2. **⚙️ Process** — We read your measurements (T-scores and bone density)
        3. **💊 Results** — We show you medication options that doctors typically recommend for your condition

        ### What It's NOT

        ❌ **Not a doctor** — We don't diagnose or prescribe
        ❌ **Not personalized medical advice** — Your situation is unique
        ❌ **Not a replacement for talking to your doctor** — That's the most important step

        ### What You'll Get

        ✅ **Simple explanation** of your bone density numbers
        ✅ **Common medication options** with side effects and costs
        ✅ **Questions to ask your doctor** to make a better decision
        ✅ **Confidence** going into your doctor visit
        """)

        st.markdown("---")

        # Continue button
        if st.button("Continue →", use_container_width=True, type="primary"):
            st.session_state.show_upload = True
            st.rerun()

    # STEP 1B: UPLOAD SCREEN
    else:
        st.markdown("""
        ### Ready to Get Started?

        Upload your DEXA report below. It should be a PDF from your doctor or radiology center.
        We'll analyze it and show you personalized medication options to discuss with your healthcare provider.
        """)

        st.markdown("---")

        st.subheader("📁 Upload Your DEXA Report")
        st.write("Select your DEXA scan PDF file (from your doctor or radiology center)")

        uploaded_file = st.file_uploader("Upload your DEXA scan PDF", type=["pdf"], key="dexa_upload")

        if uploaded_file:
            st.session_state.uploaded_file = uploaded_file
            st.session_state.step = 2
            st.rerun()

        # Back button
        st.markdown("---")
        if st.button("← Back", use_container_width=True):
            st.session_state.show_upload = False
            st.rerun()

elif st.session_state.step == 2:
    display_step_indicator(2)

    st.subheader("⚙️ Processing Your Report")
    st.write("Analyzing your DEXA scan...")

    # Extract text from PDF
    try:
        with st.spinner("Extracting data from PDF..."):
            pdf_text = ""
            with pdfplumber.open(st.session_state.uploaded_file) as pdf:
                for page in pdf.pages:
                    pdf_text += page.extract_text() or ""

            st.session_state.pdf_text = pdf_text

            # Extract DEXA metrics
            metrics = extract_dexa_metrics(pdf_text)
            st.session_state.metrics = metrics

        if metrics:
            st.success("✅ Report processed successfully!")

            # Display quick results summary
            st.write("**Detected measurements:**")
            for location, data in metrics.items():
                t_score = data["t_score"]
                bmd = data["bmd"]
                severity, emoji = classify_severity(t_score)
                bmd_text = f"{bmd:.3f} g/cm²" if bmd is not None else "N/A"
                st.write(f"- **{location}**: T-Score {t_score} {emoji} | BMD {bmd_text}")

            # Button to proceed to results
            if st.button("View Medication Recommendations →", use_container_width=True):
                st.session_state.step = 3
                st.rerun()

        else:
            st.error("⚠️ Could not extract DEXA metrics from the PDF. Please ensure the file contains T-scores.")
            if st.button("← Back to Upload"):
                st.session_state.step = 1
                st.session_state.uploaded_file = None
                st.rerun()

    except Exception as e:
        st.error(f"❌ Error processing PDF: {str(e)}")
        if st.button("← Back to Upload"):
            st.session_state.step = 1
            st.session_state.uploaded_file = None
            st.rerun()

# ===== STEP 3: MEDICATION RESULTS =====
elif st.session_state.step == 3 and st.session_state.metrics:
    display_step_indicator(3)

    metrics = st.session_state.metrics

    st.subheader("💊 Your Personalized Medication Guidance")

    # Medical Disclaimer
    st.markdown("""
    <div class="warning-box">
    <strong>⚠️ Medical Disclaimer:</strong> OsteoAdvisor provides educational information only and is NOT a substitute for professional medical advice.
    The information below is for learning purposes only. Your healthcare provider will make the final treatment decision based on your complete medical history,
    other medications, allergies, and individual risk factors. Always consult your doctor before starting any medication.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="info-box">
    <strong>👨‍⚕️ Next Step:</strong> Share this report with your doctor. Together, you'll choose the medication that's best for your unique situation.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Display DEXA Results
    st.subheader("📊 Your DEXA Results")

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

        if t_score < worst_t_score:
            worst_t_score = t_score
            worst_severity = severity

    st.dataframe(results_data, use_container_width=True, hide_index=True)

    # Overall diagnosis
    overall_emoji = classify_severity(worst_t_score)[1]
    st.markdown(f"""
    <div class="warning-box">
    <strong>Your Diagnosis:</strong> {overall_emoji} <strong>{worst_severity}</strong>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Get recommendations in priority order
    recommendations = get_medication_recommendations(worst_t_score, "")

    # PRIMARY RECOMMENDATION CARD
    if recommendations and len(recommendations) > 0:
        top_med = recommendations[0]

        st.subheader("🏆 Recommended Treatment Plan")
        st.write(f"**Most commonly recommended for {worst_severity}:**")

        if top_med in MEDICATIONS:
            top_med_info = MEDICATIONS[top_med]

            # Create a highlighted treatment plan card
            st.markdown(f"""
            <div style="background-color: #e8f4f8; padding: 2rem; border-radius: 0.5rem; border-left: 4px solid #17a2b8; margin: 1rem 0;">
            <h3 style="margin-top: 0;">🥇 {top_med}</h3>
            <p><strong>What it is:</strong> {top_med_info['indication']}</p>
            <p><strong>How it works:</strong> {top_med_info['mechanism']}</p>

            <table style="width: 100%;">
            <tr>
            <td style="width: 33%;"><strong>💊 Examples:</strong><br>{', '.join(top_med_info['examples'][:2])}</td>
            <td style="width: 33%;"><strong>💰 Cost:</strong><br>{top_med_info['cost_estimate']}</td>
            <td style="width: 33%;"><strong>📅 Dosage:</strong><br>{top_med_info['dosage']}</td>
            </tr>
            </table>

            <p style="margin-top: 1rem; font-size: 0.95rem; font-style: italic;">
            ⚠️ <strong>Important:</strong> This is the most common recommendation for your condition, but your doctor may recommend something different based on your complete medical history and other medications.
            </p>
            </div>
            """, unsafe_allow_html=True)

            # Side effects for top recommendation
            with st.expander("⚠️ Side Effects & Risks - READ BEFORE DISCUSSING WITH DOCTOR", expanded=True):
                col_left, col_right = st.columns(2)

                with col_left:
                    st.markdown("**Common Side Effects:**")
                    for side_effect in top_med_info['common_side_effects']:
                        st.markdown(f"- {side_effect}")

                with col_right:
                    st.markdown("**Important Warnings:**")
                    for warning in top_med_info['important_warnings']:
                        st.markdown(f"- {warning}")

    st.markdown("---")

    # ALL RECOMMENDED MEDICATIONS organized by dosing frequency
    st.subheader("🎯 Medication Options by Dosing Frequency")
    st.write("Choose based on your lifestyle and preference. Discuss with your doctor which is best for you.")

    # Organize medications by frequency
    freq_groups = {
        "💊 **Once Weekly** (Oral Pill)": ["Bisphosphonates"],
        "💉 **Every 6 Months** (Injection)": ["Denosumab"],
        "🏥 **Once Yearly** (IV Infusion)": ["Zoledronic Acid (Yearly IV Infusion)"],
        "💊 **Daily Injection** (For Severe Cases)": ["Teriparatide"],
        "🟠 **Hormone-Based Options**": ["Hormone Replacement Therapy (HRT)", "Selective Estrogen Receptor Modulators (SERMs)"]
    }

    for freq_category, med_classes in freq_groups.items():
        st.markdown(f"### {freq_category}")

        for med_class in med_classes:
            if med_class in MEDICATIONS:
                med_info = MEDICATIONS[med_class]

                with st.container():
                    col1, col2, col3 = st.columns([1, 1, 1])
                    with col1:
                        examples_text = "  \n".join(med_info['examples'])
                        st.markdown(f"**Examples:**  \n{examples_text}")

                    with col2:
                        st.markdown(f"**How It Works:**  \n{med_info['mechanism']}")

                    with col3:
                        st.markdown(f"**Cost:**  \n{med_info['cost_estimate']}  \n\n**Frequency:**  \n{med_info['dosage']}")

                    # Risk/Side Effects Section (More Prominent)
                    with st.expander(f"⚠️ Side Effects & Risks - {med_class}"):
                        col_left, col_right = st.columns(2)

                        with col_left:
                            st.markdown("**Common Side Effects:**")
                            for side_effect in med_info['common_side_effects']:
                                st.markdown(f"- {side_effect}")

                        with col_right:
                            st.markdown("**Important Warnings:**")
                            for warning in med_info['important_warnings']:
                                st.markdown(f"- {warning}")

                    st.markdown("---")

    st.markdown("---")

    st.markdown("""
    <div class="success-box">
    <strong>📋 Next Step:</strong> Prepare for your doctor visit using the resources in the next section.
    </div>
    """, unsafe_allow_html=True)

    # Navigation buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("← Back to Upload", use_container_width=True):
            st.session_state.step = 1
            st.session_state.show_upload = False
            st.session_state.uploaded_file = None
            st.session_state.metrics = None
            st.rerun()
    with col2:
        if st.button("Prepare for Doctor Visit →", use_container_width=True, type="primary"):
            st.session_state.step = 4
            st.rerun()
    with col3:
        if st.button("New Report ↻", use_container_width=True):
            st.session_state.step = 1
            st.session_state.show_upload = False
            st.session_state.uploaded_file = None
            st.session_state.metrics = None
            st.session_state.pdf_text = None
            st.rerun()

# ===== STEP 4: DOCTOR PREPARATION =====
elif st.session_state.step == 4 and st.session_state.metrics:
    display_step_indicator(4)

    metrics = st.session_state.metrics
    worst_t_score = 0
    for location, data in metrics.items():
        if data["t_score"] < worst_t_score:
            worst_t_score = data["t_score"]

    st.subheader("💬 Prepare for Your Doctor Visit")
    st.write("Use these resources to prepare meaningful questions and information for your healthcare provider.")

    st.markdown("---")

    st.markdown("""
    ## Conversation Starters for Your Doctor

    Use these questions to guide your discussion with your healthcare provider:
    """)

    conversation_starters = [
        {
            "question": "Based on my T-score of " + f"{worst_t_score}" + ", which medication would you recommend as the first option?",
            "why": "Helps understand your doctor's priority based on your specific severity"
        },
        {
            "question": "What are the side effects I should watch for, and when should I contact you if they occur?",
            "why": "Ensures you know what's normal vs. concerning"
        },
        {
            "question": "Are there any of these medications that won't work well with my other medications?",
            "why": "Critical to prevent drug interactions"
        },
        {
            "question": "How long will I need to take this medication, and how often will we monitor my bone density?",
            "why": "Helps you plan and understand the treatment timeline"
        },
        {
            "question": "What lifestyle changes (diet, exercise, supplements) should I make alongside medication?",
            "why": "Medication works better with supportive lifestyle changes"
        },
        {
            "question": "What's my 10-year fracture risk (FRAX score), and does that change your recommendation?",
            "why": "This assessment helps personalize your treatment plan"
        },
        {
            "question": "If I don't tolerate this medication, what's the backup option?",
            "why": "Good to know alternatives in case side effects are problematic"
        }
    ]

    for i, starter in enumerate(conversation_starters, 1):
        with st.expander(f"Q{i}: {starter['question'][:60]}..."):
            st.markdown(f"**{starter['question']}**")
            st.write(f"*Why ask:* {starter['why']}")

    st.markdown("---")

    # Doctor Visit Preparation Section
    st.subheader("📋 Prepare for Your Doctor Visit")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        ### ✅ What to Bring
        - This report (print or screenshot)
        - Your original DEXA scan
        - List of current medications
        - Your medical history
        """)

    with col2:
        st.markdown("""
        ### 🗣️ What to Discuss
        - Your treatment preferences
        - Lifestyle you can commit to
        - Any past medication experiences
        - Cost considerations
        """)

    with col3:
        st.markdown("""
        ### 📞 When to Follow Up
        - 4-6 weeks: Check for side effects
        - 6-12 months: Re-assess symptoms
        - 1-2 years: DEXA scan to track progress
        """)

    st.markdown("---")

    st.markdown("""
    <div class="success-box">
    <strong>You're ready!</strong> You now have all the information you need to make an informed decision with your doctor.
    Schedule your appointment and bring this report. Together, you'll choose the best treatment for your situation.
    </div>
    """, unsafe_allow_html=True)

    # Navigation buttons
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back to Results", use_container_width=True):
            st.session_state.step = 3
            st.rerun()
    with col2:
        if st.button("Start Over ↻", use_container_width=True):
            st.session_state.step = 1
            st.session_state.show_upload = False
            st.session_state.uploaded_file = None
            st.session_state.metrics = None
            st.session_state.pdf_text = None
            st.rerun()

# ===== FAQ SECTION (Footer) =====
st.markdown("---")
st.markdown("## ❓ Frequently Asked Questions")

col1, col2 = st.columns(2)

with col1:
    with st.expander("What is osteoporosis?"):
        st.markdown("""
        Osteoporosis means "porous bones." It's a condition where bones become weak and brittle,
        increasing the risk of fractures.
        """)

    with st.expander("What causes osteoporosis?"):
        st.markdown("""
        Common causes include:
        - Age & Menopause (estrogen drop)
        - Low calcium/vitamin D
        - Sedentary lifestyle
        - Family history
        - Certain medications
        - Smoking & alcohol
        """)

    with st.expander("Osteoporosis vs Osteopenia?"):
        st.markdown("""
        - **Osteopenia**: Low bone density (T-score -1.0 to -2.5)
        - **Osteoporosis**: Severe bone loss (T-score ≤ -2.5)

        Think of osteopenia as a warning sign.
        """)

with col2:
    with st.expander("How to strengthen bones naturally?"):
        st.markdown("""
        1. Calcium: 1000-1200mg daily
        2. Vitamin D: 600-800 IU daily
        3. Weight-bearing exercise: 30+ min/day
        4. Avoid smoking & limit alcohol
        5. Adequate protein
        6. Regular DEXA scans
        """)

    with st.expander("Risks of osteoporosis?"):
        st.markdown("""
        - Fractures from minor falls
        - Height loss
        - Disability
        - Pain & deformity
        - Increased mortality risk
        """)

    with st.expander("Can osteoporosis be reversed?"):
        st.markdown("""
        Medications & lifestyle changes can:
        - Stop bone loss
        - Increase bone density (slightly)
        - Reduce fracture risk significantly

        Early intervention is key.
        """)

# Footer
st.markdown("---")
st.markdown("""
<small>
🦴 OsteoAdvisor v1.0 | Educational Tool Only | Not a Medical Device |
Always consult healthcare professionals | Data processed locally | No data stored
</small>
""", unsafe_allow_html=True)
