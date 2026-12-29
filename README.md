# SLDG Pro — Student Career Journey

A bilingual (English / Hinglish) student career-guidance dashboard built with Streamlit and SQLite. It supports career exploration, interest assessment, course discovery, learning progress, skill plans, resume drafting/review and placement preparation.

## Run on Windows

Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
```

Then open <http://localhost:8501>.

If PowerShell does not allow virtual-environment activation, run the environment's executables directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\streamlit.exe run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
```

## Run the focused tests

```powershell
python -m unittest discover -s tests -v
```

## Copilot chat

The right-side assistant uses the Microsoft/GitHub Copilot Python SDK in tool-free mode. Install the GitHub Copilot CLI and complete its sign-in flow first; then open the app and use the refresh icon in the chat panel. The app does not embed CLI tools, access the workspace, or attach saved profile/resume data. Only messages submitted in the chat are sent to Copilot.

The default model is `gpt-4.1`. To select another model available to your Copilot account, set `SLDG_COPILOT_MODEL` before starting Streamlit.

## Features

- English and Hinglish navigation, forms, messages and saved language preference.
- Three-part workspace with icon navigation, career dashboard and a gated Copilot chat dock.
- Local student registration and login using salted PBKDF2 password hashes.
- Student profile with education level, location, annual budget, career interests and goal.
- Responsive icon-based navigation with global section/career search.
- Fourteen career areas spanning healthcare, engineering, commerce, arts, law, design, government, teaching, agriculture, defence, management, hospitality, vocational trades and technology.
- Multi-question career-interest activity with category scores, selected-answer context, alternatives and a non-diagnostic disclaimer.
- Course pathways by selected career area, plus institution discovery by study model; location, education and budget provide planning context, and known local entries are prioritized.
- Official course, institution and scholarship portals; current tuition is not asserted unless confirmed by the linked provider.
- Free learning links with persistent lesson completion.
- Career-specific technical skills, soft skills, weekly learning goals and portfolio-project tracking.
- Resume draft builder plus PDF, DOCX and TXT text extraction, section checks and optional job-description keyword comparison.
- Placement-readiness checklist, interview-practice notes and a persistent job/internship application tracker.
- Existing `sldg.db` student accounts and progress are preserved; the app adds new columns/tables without dropping existing data.

## Data and important limitations

- Student information and progress are stored in `sldg.db` on the computer running Streamlit. They are not synced to the cloud. Protect and back up this file securely.
- This starter app does not provide email verification, password reset, rate limiting, multi-device sync or a production security review. Use a unique password; deploy publicly only after adding appropriate security controls and HTTPS.
- Course durations and eligibility text are guidance, not admission decisions. Confirm current rules, recognition, course availability, total costs and scholarships on official portals.
- SLDG does not invent current institution fees, rankings, placement rates or admission guarantees. The finder uses the student's budget as planning context, but fees must be verified before treating a route as affordable.
- The interest activity is exploratory and is not a scientifically validated assessment or career diagnosis.
- The resume tool is an advisory text/keyword checker, not an employer's ATS or a hiring prediction. Scanned PDFs require OCR; visual layout and formatting cannot be reliably certified from extracted text.
- Copilot chat requires a separately installed and authenticated Copilot CLI/account. Chat messages are sent to GitHub Copilot only when submitted; profile and resume content are not included automatically.
- YouTube links open external search results. Review the instructor, content and certificate claims before relying on a resource.
