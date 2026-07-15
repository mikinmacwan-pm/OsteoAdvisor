# 🚀 Quick Start Guide

Get **OsteoAdvisor** running in 5 minutes!

## Installation & Setup

### Option 1: Local Installation (Recommended for Testing)

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/OsteoAdvisor.git
cd OsteoAdvisor

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```

The app will open automatically at **http://localhost:8501**

### Option 2: Deploy to Streamlit Cloud (Free)

1. Push your code to GitHub
2. Go to https://share.streamlit.io
3. Connect your GitHub repo
4. Deploy in one click!

## Using OsteoAdvisor

### Step 1: Get Your DEXA Report
- Request a copy from your doctor/radiology center
- Should be a PDF file containing bone density measurements

### Step 2: Upload & Analyze
1. Open OsteoAdvisor
2. Click **"Upload & Analyze"** tab
3. Upload your DEXA PDF
4. View your results instantly

### Step 3: Review Medications
- See personalized recommendations based on your T-scores
- Read side effects, warnings, and costs
- Share with your healthcare provider

### Step 4: Consult Your Doctor
- Print this report or screenshot
- Discuss with your physician
- Make informed treatment decisions together

## Troubleshooting

### Issue: "ModuleNotFoundError: pdfplumber"
**Solution:** Run `pip install -r requirements.txt` again

### Issue: PDF upload not working
**Solution:** Ensure your PDF contains T-scores (standard DEXA reports do)

### Issue: Server won't start
**Solution:** Make sure port 8501 is available
```bash
# Check if port is in use
lsof -i :8501

# Try a different port
streamlit run app.py --server.port=8502
```

## Testing with Sample Report

A sample anonymized DEXA report is included:
- File: `sample_dexa_report.txt`
- Test it by copying content and creating a sample PDF

## Features to Test

- ✅ PDF upload and text extraction
- ✅ T-score parsing (spine, hip, femoral neck)
- ✅ WHO severity classification
- ✅ Medication recommendations
- ✅ Side effects display
- ✅ Medical disclaimers
- ✅ FAQ and education section

## System Requirements

- Python 3.8+
- 50MB disk space
- Modern web browser (Chrome, Safari, Firefox, Edge)
- Internet connection (for initial install)

## Support & Feedback

Found a bug? Have ideas? Open an issue on GitHub!

---

**Ready to help patients understand their bone health.** 🦴
