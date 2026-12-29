# Job Agent

### Linux-native job search automation and AI-powered recruitment intelligence

![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?logo=playwright&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![AI](https://img.shields.io/badge/AI-Local%20LLM-8A2BE2)
![Linux](https://img.shields.io/badge/Platform-Debian%20Linux-A81D33?logo=debian&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange)
![Project version](https://img.shields.io/badge/Project%20Version-1.0-blue)
![Development branch](https://img.shields.io/badge/Development%20Branch-alpha-purple)

**Job Agent** is an open-source Python project designed to automate job vacancy collection, analyse job descriptions with locally hosted language models, and help manage the job application process.

It combines browser automation, SQLite, local AI and an Excel-based workflow. The project is developed Linux-first, with an emphasis on privacy, transparency and keeping the user in control.

> **Collect opportunities. Understand requirements. Find relevant jobs. Manage applications.**

---

## Contents

- [Project vision](#project-vision)
- [Product versions](#product-versions)
- [Version 1.0 — Manual-assisted workflow](#version-10--manual-assisted-workflow)
- [Version 2.0 — Full recruitment automation](#version-20--full-recruitment-automation)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Local AI analysis](#local-ai-analysis)
- [Project structure](#project-structure)
- [Development roadmap](#development-roadmap)
- [Design principles](#design-principles)
- [Contributing](#contributing)
- [Security](#security)
- [Author](#author)
- [License](#license)

## Project vision

Finding a suitable job involves more than collecting vacancy links.

Job descriptions contain information about:

- Technical skills, tools and platforms.
- Professional experience and qualifications.
- Languages and communication requirements.
- Responsibilities and expectations.
- Employment conditions and location.
- Candidate compatibility and potential skills gaps.

Job Agent turns this information into structured, searchable data.

The project uses a locally hosted language model to extract relevant requirements from complete job descriptions. A configurable candidate profile is then used to assess job relevance.

The long-term objective is to support the complete recruitment process, from discovering a vacancy to maintaining an accurate history of applications.

## Product versions

Job Agent is planned around two major versions.

| Version | Description | User interaction |
|---|---|---|
| **1.0** | Working manual-assisted job search system | Excel review and manual application tracking |
| **2.0** | Expanded recruitment and application management system | Automated workflows with user approval and control |

Version 1.0 establishes a reliable foundation. Version 2.0 builds on the same database, scraper, AI parser and candidate profile.

---

## Version 1.0 — Manual-assisted workflow

<badge color="success">Initial product scope</badge>

Version 1.0 focuses on delivering a practical end-to-end workflow without building an unnecessary dashboard or complex application platform.

The existing Python application, Jobs.lu scraper, SQLite database and local AI parser provide the technical foundation.

### Workflow

| # | Stage | First implementation |
|---:|---|---|
| 1 | Scrape | Collect vacancies using the existing Jobs.lu or Luxembourg ADEM scraper |
| 2 | Update | Insert or update records using stable Job IDs |
| 3 | Description | Retrieve and store full job descriptions |
| 4 | Extract | Analyse descriptions using the existing local AI parser |
| 5 | Validate | Validate extracted facts against supporting evidence |
| 6 | Profile | Load candidate requirements from `config/job_profile.yaml` |
| 7 | Match | Compare vacancy requirements with the candidate profile |
| 8 | Filter | Classify vacancies using the matching engine's relevance categories |
| 9 | Select | Review and select vacancies in Excel |
| 10 | Apply | Manually record application date and CV file path |
| 11 | Track | Maintain application status and notes in Excel |
| 12 | Export | Generate and synchronise the Excel workbook |

### How it works

1. Start the local LLM service.
2. Run the vacancy collection process.
3. Save new and updated vacancies in SQLite.
4. Retrieve full job descriptions.
5. Extract and validate requirements using local AI.
6. Compare the requirements with the candidate profile.
7. Export the results to Excel.
8. Review vacancies and select relevant opportunities.
9. Apply manually and record the application date and CV path.
10. Synchronise the workbook during the next search without losing application information.

### Excel workbook

Excel is the primary human-facing interface in Version 1.0.

The initial workbook is expected to contain:

| Field | Description |
|---|---|
| Job ID | Permanent internal vacancy identifier |
| Date found | First discovery date |
| Company | Employer |
| Position | Vacancy title |
| Location | Job location |
| Description | Job description or reference |
| Requirements | Extracted requirements |
| Match category | Excellent / Good / Partial / Low / Limited data |
| Match explanation | Reasons for the classification |
| Vacancy URL | Original vacancy link |
| Date applied | Manually recorded application date |
| CV path | Path to the submitted CV |
| Status | Current application status |
| Notes | User-maintained comments |

The synchronization process must preserve user-maintained fields when new vacancies are collected and the workbook is regenerated.

**Data ownership:**

- SQLite stores the persistent vacancy and analysis data.
- Excel provides a practical interface for reviewing vacancies and maintaining application information.
- The synchronization process imports manual changes before generating an updated workbook.
- Stable Job IDs identify records; spreadsheet row numbers are never used as identifiers.

### Version 1.0 objectives

- Reliable Jobs.lu collection and pagination.
- Stable vacancy identification and database updates.
- Full job-description storage.
- Local AI requirement extraction.
- Evidence-based validation.
- Configurable candidate profile.
- Basic rule-based matching.
- Excel export and safe synchronization.
- Manual application tracking.

The goal is a usable system with a minimum number of moving parts.

---

## Version 2.0 — Full recruitment automation

<badge color="info">Long-term target</badge>

Version 2.0 expands Job Agent from a manual-assisted job search tool into a complete recruitment workflow management system.

It builds on the Version 1.0 foundation and progressively automates repetitive operations while preserving user approval for important decisions.

### 1. Multi-source vacancy collection

- Support multiple job platforms.
- Reusable source-specific scrapers.
- Scheduled vacancy collection.
- Pagination and completeness checks.
- Stable identification across different sources.
- Duplicate detection without losing distinct vacancies.
- Vacancy availability and expiry tracking.

### 2. Vacancy and description management

- Persistent vacancy history.
- Description snapshots and change detection.
- Tracking of first-seen and last-seen dates.
- Active, inactive and expired vacancy states.
- Preservation of historical records.
- Linking applications to the relevant vacancy description.

### 3. AI-powered requirement analysis

- Structured extraction of job requirements.
- Evidence-backed extracted facts.
- Requirement importance classification.
- Technical skills and technology identification.
- Experience, education and certification analysis.
- Language and employment-condition extraction.
- Improved handling of long descriptions.
- Validation and traceability of AI-generated information.

### 4. Candidate profile and matching

- Persistent candidate profile.
- Configurable skills and experience.
- Language proficiency requirements.
- Employment preferences.
- Location and commuting constraints.
- Work authorisation requirements.
- Rule-based and advanced relevance scoring.
- Skills-gap analysis.
- Explainable job recommendations.

### 5. Application management

- Individual application records.
- Application status history.
- Application date and acknowledgement tracking.
- Interview and technical-test events.
- Offer, rejection and withdrawal tracking.
- Follow-up reminders.
- Application notes and communication history.

### 6. CV and document management

- Multiple CV versions.
- Cover-letter versions.
- Documents linked to individual applications.
- Preservation of submitted document copies.
- Submission dates and file references.
- File checksums for document integrity.
- Historical document tracking without overwriting previously submitted versions.

### 7. Automated workflow

- Unified update and processing commands.
- Scheduled collection and analysis.
- Automatic processing of new vacancies.
- Re-analysis when descriptions change.
- Automatic matching and filtering.
- Notifications about relevant opportunities.
- User approval before submitting applications.

### 8. Reporting and statistics

- Vacancy collection statistics.
- Relevant-job distribution.
- Application pipeline overview.
- Application response tracking.
- Interview and offer statistics.
- Search history and performance reports.
- Excel and other report exports.

### Version 2.0 objectives

The intended result is a system that can manage the full lifecycle:

**Discover → Collect → Analyse → Match → Select → Prepare → Apply → Track → Report**

Automation should reduce repetitive work, not remove user control over applications and professional communication.

---

## Architecture

Job Agent uses a Python application as its core, with browser automation, SQLite persistence and local AI analysis.

```text
                    JOB AGENT
                        |
                        v
               +------------------+
               |    Python Core   |
               +------------------+
                        |
          +-------------+-------------+
          |             |             |
          v             v             v
     +----------+  +----------+  +----------+
     | Scraper  |  | Database |  | AI Engine|
     |Playwright|  | SQLite   |  | llama.cpp|
     +----------+  +----------+  +----------+
          |             |             |
          v             |             v
     +----------+       |       +------------+
     | Job      |       |       | Structured |
     | Sources  |       |       | Facts      |
     +----------+       |       +------------+
                        |
                        v
                +---------------+
                | Job Matching  |
                | Candidate     |
                | Profile       |
                +---------------+
                        |
                        v
                +---------------+
                | Excel Workflow|
                | Version 1.0   |
                +---------------+
                        |
                        v
                +---------------+
                | Applications  |
                | and Reporting |
                | Version 2.0   |
                +---------------+
```

*The diagram represents the intended architecture. Not every Version 2.0 component is implemented.*

### Main components

| Component | Responsibility |
|---|---|
| Python | Application logic and workflow |
| Playwright | Browser automation |
| Jobs.lu scraper | Vacancy collection |
| SQLite | Persistent data storage |
| Local LLM | Job-description analysis |
| Candidate profile | Configurable search criteria |
| Matching engine | Requirement comparison |
| Excel | Human-facing review and tracking in Version 1.0 |

SQLite remains the persistent source of truth. Additional interfaces and automation can be introduced without replacing the core data model.

## Technology stack

| Component | Technology | Purpose |
|---|---|---|
| Runtime | Python 3.13+ | Application logic |
| Browser automation | Playwright | Browser interaction |
| Browser engine | Chromium | Web navigation |
| Job source | Jobs.lu | Initial vacancy source |
| Database | SQLite | Persistent storage |
| Data interchange | JSON | Structured data |
| AI inference | llama.cpp | Local LLM execution |
| Language model | GGUF-compatible models | Job analysis |
| API | OpenAI-compatible API | Local model communication |
| Configuration | YAML | Candidate profile |
| Spreadsheet | Excel / XLSX | Review and application tracking |
| Operating system | Debian GNU/Linux | Native execution |
| Version control | Git | Source management |
| Configuration management | Ansible | Development environment provisioning |

## Getting started

### Requirements

- Debian GNU/Linux or a compatible Linux distribution.
- Python 3.13 or newer.
- Git.
- Chromium support through Playwright.
- Internet connection for vacancy collection.
- Local LLM infrastructure for AI-powered analysis.

AI inference requires additional hardware resources depending on the selected model and quantization.

### Installation

Clone the repository:

```bash
git clone --branch alpha https://github.com/gavelWeb/job-agent.git
cd job-agent
```

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Install Chromium for Playwright:

```bash
python -m playwright install chromium
```

### Configuration

The candidate profile is stored in:

```text
config/job_profile.yaml
```

This file defines the criteria used to assess vacancies, such as:

- Target positions and professional areas.
- Technical skills.
- Languages.
- Employment preferences.
- Location and commuting constraints.
- Work authorisation requirements.

The profile should be editable without changing application code.

### Starting the application

The project startup script is:

```bash
./scripts/start.sh
```

The local AI inference service is managed separately from the Python application.

Refer to the relevant project scripts and configuration for the current runtime setup.

## Local AI analysis

Local AI is a central part of Job Agent.

The application communicates with a locally hosted language model through an OpenAI-compatible API. This allows job descriptions to be analysed without sending their content to an external AI provider.

### Current implementation

- llama.cpp inference server integration.
- OpenAI-compatible local API.
- Python LLM client.
- Structured job-description parser.
- JSON-based extraction.
- Evidence validation.
- SQLite persistence of extracted facts.
- Parser execution tracking.

### Run the parser

Activate the project environment:

```bash
source .venv/bin/activate
```

Analyse a specific database record:

```bash
python -m app.ai.job_parser --job-id 1
```

Process a limited number of jobs:

```bash
python -m app.ai.job_parser --limit 1
```

Check available parser options:

```bash
python -m app.ai.job_parser --help
```

The parser is designed to:

1. Retrieve a vacancy description from SQLite.
2. Submit the description to the local model.
3. Request structured information.
4. Validate the returned facts and evidence.
5. Associate the facts with the original vacancy.
6. Save validated results.
7. Record parser execution.

The selected model and inference configuration can change independently of the Python application.

## Project structure

The project is organised around a small Python core and supporting configuration, data and scripts.

```text
job-agent/
├── app/
│   ├── main.py
│   ├── browser.py
│   ├── database.py
│   ├── sources/
│   │   ├── jobs_lu.py
│   │   └── jobs_lu_details.py
│   └── ai/
│       ├── llama_client.py
│       └── job_parser.py
│
├── config/
│   └── job_profile.yaml
│
├── data/
│   ├── job_agent.db
│   ├── jobs_lu_latest.json
│   └── exports/
│       └── job_agent.xlsx
│
├── documents/
│   ├── cv/
│   ├── cover_letters/
│   └── applications/
│
├── scripts/
│   └── start.sh
│
├── ansible/
├── requirements.txt
├── .gitignore
└── README.md
```

*This is the intended logical layout. Individual files and folders may differ in the current repository.*

The `data/` and `documents/` directories may contain private information and must not be committed to version control.

## Development roadmap

Development is prioritised around delivering Version 1.0 before expanding into Version 2.0.

### Version 1.0 — Foundation and manual workflow

- [x] Python application foundation.
- [x] Debian Linux development environment.
- [x] Playwright and Chromium integration.
- [x] Jobs.lu vacancy collection.
- [x] SQLite integration.
- [x] Persistent vacancy records.
- [x] Local LLM integration.
- [x] Initial AI job parser.
- [x] Structured fact extraction.
- [x] Evidence validation.
- [x] Candidate profile YAML configuration.
- [ ] Verify and complete vacancy pagination and updates.
- [ ] Finalise stable vacancy identity and duplicate handling.
- [ ] Ensure full descriptions are stored and updated.
- [x] Implement profile-based vacancy matching.
- [x] Implement relevance scoring and explainable match categories.
- [x] Implement Excel export.
- [x] Implement Excel import and synchronization of application fields.
- [ ] Continue validating repeated search cycles and edge cases.

### Version 2.0 — Full recruitment workflow

- [ ] Multiple job-source integrations.
- [ ] Vacancy history and availability tracking.
- [ ] Description snapshots and change detection.
- [ ] Advanced candidate profile management.
- [ ] Improved matching and skills-gap analysis.
- [ ] Application records and status history.
- [ ] CV and cover-letter version management.
- [ ] Document integrity and submission history.
- [ ] Scheduled collection and processing.
- [ ] Notifications and follow-up reminders.
- [ ] Application reporting and statistics.
- [ ] Additional export and reporting formats.

## Design principles

### Linux first

Developed natively on Debian GNU/Linux. The project aims to remain lightweight and avoid unnecessary infrastructure dependencies.

### Local AI first

Local inference provides control over model selection, data processing and infrastructure.

### Simple architecture

Start with Python, SQLite, YAML and Excel. Add services and interfaces only when there is a clear requirement.

### Data integrity

Preserve vacancy identity, description history and application records. Repeated searches must not create duplicates or destroy user-maintained information.

### Human in control

AI assists with analysis and recommendations. The user makes the final decisions about vacancy selection and applications.

### Privacy by design

Candidate profiles, CVs, application records and local databases should remain under the user's control.

### Responsible automation

Vacancy collection should respect applicable legislation, website terms, rate limits and privacy requirements.


### ADEM JobBoard integration

Job Agent can collect public vacancies from the [ADEM JobBoard](https://adem.public.lu/fr/jobboard.html) in addition to Jobs.lu.

The ADEM scraper:
- Uses the public, unauthenticated candidate-facing JobBoard.
- Stores ADEM vacancy references as stable external IDs under the `adem` source.
- Currently imports listing-card metadata; full ADEM detail-page description extraction is not included in this first integration.
- Exports listings to `data/adem_latest.json` and imports them into the same SQLite database.
- Fails safely when ADEM reports that offers are temporarily unavailable or when the page structure changes; it does not overwrite the last successful export with an empty result.
- Does not submit applications or attempt to access restricted services.

Run the normal workflow (both sources):

```bash
python -m app.main
```

Run only the existing Jobs.lu workflow:

```bash
python -m app.main --skip-adem
```

Test the ADEM normalization and outage handling:

```bash
python -m unittest discover -s tests -p 'test_adem_scraper.py' -v
```

ADEM may temporarily disable public vacancy display. A failed ADEM collection stops the normal workflow rather than silently presenting an incomplete multi-source update; use `--skip-adem` to process Jobs.lu independently.

## Contributing

Before opening an issue or pull request, read the project contribution documentation:

- [Contributing guide](CONTRIBUTING.md) — development setup, contribution workflow and project expectations.
- [Issue guidelines](docs/ISSUE_GUIDELINES.md) — how to report bugs, request features and provide useful evidence.
- [Pull request guidelines](docs/PULL_REQUEST_GUIDELINES.md) — branch, implementation, testing and submission requirements.
- [Review and merge instructions](docs/REVIEW_AND_MERGE.md) — review criteria, approval and merge procedure.
- [Issue templates](.github/ISSUE_TEMPLATE/) — structured bug reports, feature requests and tasks.
- [Pull request template](.github/pull_request_template.md) — the checklist used when opening a PR.


**Job Agent is open to developers, students, IT professionals and anyone interested in learning through practical development.**

Contributions are welcome in:

| Area | Technologies and skills |
|---|---|
| Backend development | Python, SQL, SQLite |
| Browser automation | Playwright, Chromium |
| Artificial intelligence | LLMs, llama.cpp |
| Data engineering | JSON, YAML, validation |
| Infrastructure | Linux, networking, DevOps, Ansible |
| Testing | Python testing, debugging |
| Documentation | Markdown, technical writing |
| Recruitment workflows | Job search, matching, application management |

### How to participate

1. Explore the repository.
2. Check existing issues.
3. Report bugs or suggest improvements.
4. Fork the repository and experiment.
5. Submit pull requests and participate in technical discussions.

The objective is to build a useful open-source project while creating opportunities for learning, experimentation and collaboration.

## Security

Never commit:

- Passwords or API tokens.
- Authentication credentials.
- Private candidate information.
- CVs and personal application documents.
- Local environment files.
- Private database contents.
- Generated reports containing personal information.

Keep private data and secrets outside version control.

## Author

**Igor Gavelyuk**

DevOps Engineer | Linux & Infrastructure | Automation | AI

- GitHub: [github.com/gavelWeb](https://github.com/gavelWeb)
- LinkedIn: [linkedin.com/in/gavelyuk](https://www.linkedin.com/in/gavelyuk/)

## License

No license has been specified in this README. Check the repository for licensing information before redistributing or reusing the code.

---

*Built on Debian. Developed with Python. Powered by local AI. Open to collaboration.*

**Job Agent — from collecting job opportunities to managing the recruitment process.**
