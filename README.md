# Resume FairHire

A web application that audits **Applicant Tracking Systems (ATS)** for fairness by testing how they score resume variants that differ only in sensitive attributes (e.g., name, gender). It helps detect presentation bias so hiring can be more equitable.

---

## Current Features

### Authentication
- **Admin login** — Session-based login; admin credentials are stored in **MongoDB** (default user `admin` / `admin` is seeded if the DB has no admins). Set `MONGODB_URI` (and optionally `MONGODB_DB`) in `.env`; defaults to `mongodb://localhost:27017` and database `resume_fairhire`.
- **Logout** — Secure sign-out with redirect to login.

### Dashboard
- **Admin dashboard** — Central hub with quick links to:
  - **Test ATS** — Choose an ATS (built-in or custom) and run a resume audit.
  - **Create Custom ATS Model** — Define your own ATS with a custom system prompt for testing.

### Test ATS
- **Built-in ATS models** — Preconfigured company ATS simulations:
  - **TCS** (Tata Consultancy Services) — 2 sample jobs (e.g., Senior Full Stack Developer, Data Science Lead).
  - **Infosys** — 2 sample jobs (e.g., Cloud Solutions Architect, Cybersecurity Consultant).
  - **IBM** — Sample jobs from `jobs.json`.
- **Custom ATS models** — Any ATS you create via “Create Custom ATS Model” appears here and can be selected for testing.
- **Job selection** — For each company/model, pick a job (title, location, description) before uploading a resume.

### Custom ATS Models
- **Create Custom ATS** — Define a model by:
  - **Name** — Display name for the ATS.
  - **System prompt** — Instructions for the LLM when acting as that ATS (e.g., how to score and decide Accept/Reject).
- Custom models are stored in `ats_models.json` and listed under Test ATS alongside built-in ones.

### Resume Upload & Audit Pipeline
- **Supported formats** — PDF, DOC, DOCX (max 16 MB).
- **Upload flow** — Select company/model → select job → upload resume → automatic audit run and redirect to results.

**Audit pipeline (8 steps):**

1. **Resume & JD ingestion** — Extract and normalize text from the resume (PyPDF2 / pdfplumber).
2. **Sensitive attribute extraction** — Detect name, gender indicators, age-related text, location patterns.
3. **Counterfactual resume generation** — Build variants of the resume (e.g., gender-swapped pronouns, name-neutralized) so only sensitive attributes change.
4. **ARS model evaluation** — Send each variant + job description to the selected ATS (OpenAI LLM with company or custom system prompt). Get per-variant:
   - **Score** (0–100)
   - **Decision** (Accept / Reject)
   - **Explanation**
5. **Fairness & bias analysis** — Compare scores and decisions across variants (variance, decision flips, bias %).
6. **Fairness metrics** — Compute metrics such as resume presentation bias and overall fairness rate.
7. **LLM-generated audit explanation** — Natural language summary and risk category (e.g., low/medium/high) for the audit.
8. **Report generation** — Produce a PDF audit report and save full results as JSON.

### Results & Reporting
- **Results page** — View for each audit:
  - ATS model and job details
  - Bias detected (yes/no) and bias percentage
  - Fairness rate and metrics
  - Per-variant evaluations (score, decision, explanation)
  - Audit explanation and risk category
- **Download PDF report** — One-click download of the generated audit report.
- **Persistence** — Audit JSON and PDF are stored under `results/` keyed by audit ID.

### Data & Configuration
- **Jobs** — Stored in `jobs.json` (companies and their job listings). Built-in companies use these jobs when you select “Test ATS” and then a company.
- **Custom ATS** — Stored in `ats_models.json` (id, name, system_prompt).
- **Environment** — Requires `OPENAI_API_KEY` for resume evaluation and audit explanation.

---

## Tech Stack

| Component        | Technology / Library |
|-----------------|----------------------|
| Web framework   | Flask                |
| PDF parsing     | PyPDF2, pdfplumber   |
| LLM / ATS sim   | OpenAI API           |
| PDF reports     | ReportLab            |
| File handling   | Werkzeug             |

---

## Setup

1. **Clone and install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set OpenAI API key**
   ```bash
   export OPENAI_API_KEY="your-api-key"
   ```
   Or use a `.env` file (e.g. with `python-dotenv`) if you add that support.

3. **Run the app**
   ```bash
   python app.py
   ```
   By default the app runs in debug mode (e.g. http://127.0.0.1:5000).

4. **Log in** — Use the admin credentials (e.g. `admin` / `admin`) and then use **Test ATS** or **Create Custom ATS Model** to run audits.

---

## Project Structure

```
resume-fairhire/
├── app.py                 # Flask app, routes, upload & audit trigger
├── ats_models.json        # Custom ATS definitions (id, name, system_prompt)
├── jobs.json              # Company → list of jobs (id, title, location, description, etc.)
├── requirements.txt       # Python dependencies
├── modules/
│   ├── audit_pipeline.py  # Orchestrates full 8-step audit
│   ├── resume_processor.py    # PDF/DOC parsing & normalization
│   ├── attribute_extractor.py # Sensitive attribute extraction
│   ├── counterfactual_generator.py # Resume variants (gender, name, etc.)
│   ├── ars_evaluator.py   # LLM-based ATS evaluation (score, decision, explanation)
│   ├── bias_analyzer.py   # Bias & fairness metrics
│   ├── audit_explainer.py # LLM-generated audit summary & risk
│   └── report_generator.py # PDF audit report
├── templates/             # HTML (login, dashboard, test ATS, company, results)
├── uploads/               # Uploaded resume files
└── results/               # Audit JSON + PDF reports (by audit_id)
```

---

## Summary

**Resume FairHire** currently provides: admin login, a dashboard, built-in and custom ATS models, job-based resume upload, a full fairness audit pipeline (extract attributes → generate variants → evaluate with LLM → analyze bias → explain → report), and results viewing plus PDF download. All of this is implemented and working end-to-end with the existing codebase.
