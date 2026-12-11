# Job Agent

### Linux-native job search automation and AI-powered recruitment intelligence

![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?logo=playwright&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![AI](https://img.shields.io/badge/AI-Local%20LLM-8A2BE2)
![Linux](https://img.shields.io/badge/Platform-Debian%20Linux-A81D33?logo=debian&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange)

**Job Agent** is an open-source Python project for collecting job vacancies, extracting structured information from job descriptions, and analysing opportunities with locally hosted language models.

It combines browser automation, data collection, SQLite storage and local AI inference. The goal is to turn unstructured vacancy descriptions into searchable information that can support better-informed career decisions.

> **Find opportunities. Understand requirements. Identify skills. Make better career decisions.**

---

## Contents

- [Project vision](#project-vision)
- [Current status](#current-status)
- [Workflow overview](#workflow-overview)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Configuration management with Ansible](#configuration-management-with-ansible)
- [Local AI analysis](#local-ai-analysis)
- [AI analysis and job matching](#ai-analysis-and-job-matching)
- [Project structure](#project-structure)
- [Development roadmap](#development-roadmap)
- [Design principles](#design-principles)
- [Contributing](#contributing)
- [Security](#security)
- [Author](#author)
- [License](#license)

## Project vision

Finding a suitable job involves more than collecting vacancy links. A job description can contain information about:

- Technical skills, tools and platforms.
- Professional experience and qualifications.
- Languages and communication requirements.
- Responsibilities and expectations.
- Employment conditions and location.
- Work authorisation requirements.
- Potential compatibility with a candidate's profile.

Job Agent aims to collect this information and make it structured and searchable. Rather than relying only on keyword matching, the project uses local AI models to extract relevant facts from complete job descriptions.

The longer-term objective is to build a complete job-search workflow, from vacancy discovery and analysis to application management and reporting.

An important design objective is to keep data processing local, transparent and under the developer's control.

## Current status

The project has evolved from a browser-automation prototype into a database-backed Python application with an initial AI-powered analysis component.

### Implemented components

**Browser automation and collection**

- Python application with Playwright integration.
- Chromium browser execution.
- Jobs.lu vacancy discovery.
- Job listing and detail-page inspection.
- Job-detail extraction and browser diagnostics.
- Pagination support in the Jobs.lu scraper (requires continued verification).

**Data and database**

- Structured vacancy collection and JSON export.
- SQLite storage for persistent job records.
- Source-specific and external job identifiers.
- Database indexing and structured job facts.
- Parser execution records.

**Local AI**

- llama.cpp inference server integration.
- OpenAI-compatible local API.
- Python client for communication with local models.
- Initial parser for extracting structured information from job descriptions.
- Validation and persistence of extracted facts.

### AI extraction fields

The parser is designed to extract information such as:

| Category | Examples |
|---|---|
| Technical skills | Linux, Python, networking, automation |
| Technology | Frameworks, languages and platforms |
| Responsibilities | Expected duties and tasks |
| Experience | Required professional experience |
| Language | Required languages and proficiency |
| Education | Educational requirements |
| Certification | Professional certificates |
| Contract | Employment conditions and contract type |
| Location | Job location and work arrangements |
| Work authorisation | Residency and employment eligibility |
| Other requirements | Additional relevant requirements |

Extracted facts are associated with their source job and can include importance and supporting evidence.

The parser supports processing an individual job or a limited number of records from the command line.

### Current development state

The current implementation provides the foundation for vacancy collection, structured storage and AI-based requirement extraction.

The complete recruitment intelligence workflow is not yet implemented. In particular, persistent candidate profiles, explainable job matching, application management, document versioning and reporting remain planned components.

The roadmap below identifies these gaps and separates existing functionality from planned development.

## Workflow overview

The intended Job Agent workflow is:

**Scrape → Update → Extract → Match → Select → Apply → Track → Export**

The expanded workflow separates the supporting stages required to make each operation reliable and traceable.

### End-to-end workflow

```text
                    JOB AGENT
                        |
                        v
              +-------------------+
              | 1. SCRAPE         |
              | Discover vacancies|
              +-------------------+
                        |
                        v
              +-------------------+
              | 2. UPDATE         |
              | Detect new and    |
              | changed vacancies |
              +-------------------+
                        |
                        v
              +-------------------+
              | 3. DESCRIPTION    |
              | Fetch and preserve|
              | job descriptions |
              +-------------------+
                        |
                        v
              +-------------------+
              | 4. EXTRACT        |
              | AI requirement    |
              | extraction        |
              +-------------------+
                        |
                        v
              +-------------------+
              | 5. VALIDATE       |
              | Validate evidence |
              | and classify facts|
              +-------------------+
                        |
                        v
              +-------------------+
              | 6. JOB PROFILE    |
              | Candidate skills  |
              | and preferences   |
              +-------------------+
                        |
                        v
              +-------------------+
              | 7. MATCH          |
              | Compare job       |
              | and profile       |
              +-------------------+
                        |
                        v
              +-------------------+
              | 8. FILTER & RANK  |
              | Score and rank    |
              | suitable vacancies|
              +-------------------+
                        |
                        v
              +-------------------+
              | 9. SELECT         |
              | Review shortlist  |
              | and select jobs   |
              +-------------------+
                        |
                        v
              +-------------------+
              | 10. APPLY         |
              | Prepare and submit|
              | applications      |
              +-------------------+
                        |
                        v
              +-------------------+
              | 11. TRACK         |
              | Status, events and|
              | interview history |
              +-------------------+
                        |
                        v
              +-------------------+
              | 12. EXPORT        |
              | Reports and       |
              | statistics        |
              +-------------------+
```

### Workflow components and status

| # | Stage | Component | Status |
|---:|---|---|---|
| 1 | Scrape | Source-specific vacancy discovery and pagination | Implemented / verify |
| 2 | Update | New vacancy detection, duplicate handling and listing updates | Partial |
| 3 | Description | Full description retrieval and historical snapshots | Partial |
| 4 | Extract | AI-based structured requirement extraction | Implemented |
| 5 | Validate | Evidence validation and requirement classification | Partial / extend |
| 6 | Profile | Persistent candidate profile and search preferences | Planned |
| 7 | Match | Compare vacancy requirements with candidate profile | Planned |
| 8 | Filter | Configurable filtering, relevance scoring and ranking | Planned |
| 9 | Select | Human review and vacancy selection | Planned |
| 10 | Apply | Application records and document submission history | Planned |
| 11 | Track | Application dates, status changes, interviews and outcomes | Planned |
| 12 | Export | Excel/CSV reports, text views and statistics | Planned |

The stages represent logical responsibilities, not a requirement to create twelve separate services or applications. Components should remain simple and reuse the existing Python and SQLite architecture.

## Architecture

The application is organised around a Python core, browser-based collection, SQLite persistence and a local AI analysis component.

```text
                         JOB AGENT
                             |
                             v
                    +------------------+
                    |    Python Core   |
                    |   Application    |
                    +------------------+
                             |
              +--------------+--------------+
              |                             |
              v                             v
      +---------------+             +---------------+
      | Browser       |             | Database      |
      | Automation    |             | Management    |
      | Playwright    |             | SQLite        |
      +---------------+             +---------------+
              |                             |
              v                             v
      +---------------+             +---------------+
      | Chromium      |             | job_agent.db  |
      | Jobs.lu       |             | jobs          |
      +---------------+             | job_facts     |
              |                     | parser_runs   |
              v                     +---------------+
      +---------------+
      | Job listings  |
      | Job details   |
      +---------------+
              |
              v
      +----------------+
      | Structured job |
      | data           |
      +----------------+
              |
              v
      +----------------+
      | AI engine      |
      | app.ai         |
      +----------------+
              |
              v
      +----------------+
      | Python LLM     |
      | client         |
      +----------------+
              |
              v
      +----------------+
      | llama.cpp      |
      | Local LLM      |
      +----------------+
              |
              v
      +----------------+
      | Structured job |
      | facts/evidence |
      +----------------+
              |
              v
      +----------------+
      | Planned job    |
      | profile and    |
      | matching       |
      +----------------+
              |
              v
      +----------------+
      | Planned        |
      | application    |
      | management     |
      +----------------+
              |
              v
      +----------------+
      | Planned reports|
      | and exports    |
      +----------------+
```

*The diagram shows current application components and the intended future data flow. Profile management, matching, application management and reporting are planned extensions.*

## Technology stack

| Component | Technology | Purpose |
|---|---|---|
| Runtime | Python 3.13+ | Application logic |
| Browser automation | Playwright | Browser interaction |
| Browser engine | Chromium | Web navigation |
| Job source | Jobs.lu | Vacancy collection |
| Database | SQLite | Persistent storage |
| Data interchange | JSON | Structured data |
| AI inference | llama.cpp | Local LLM execution |
| Language model | Configurable local GGUF model | Job-description analysis |
| API | OpenAI-compatible API | Local model communication |
| Operating system | Debian GNU/Linux | Native execution |
| Version control | Git | Source management |
| Configuration management | Ansible | Debian environment provisioning |

## Getting started

### Requirements

- Debian GNU/Linux or a compatible Linux distribution.
- Python 3.13 or newer.
- Git.
- Chromium support through Playwright.
- Internet connection for collecting vacancies.
- Local LLM infrastructure for AI-powered analysis.

AI inference requires additional hardware resources depending on the selected model and quantization.

### Installation

Clone the repository:

```bash
git clone https://github.com/gavelWeb/job-agent.git
cd job-agent
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Install Chromium for Playwright:

```bash
python -m playwright install chromium
```

### Start the application

The project includes a startup script:

```bash
./scripts/start.sh
```

**Important:** Review `scripts/start.sh` before running it. The script includes Git synchronization operations and may update or push repository changes as part of its workflow.

The startup script should not be treated as a passive application launcher.

## Configuration management with Ansible

The repository includes an Ansible project for provisioning and verifying the Debian development environment.

The responsibilities are intentionally separated:

- **Ansible** prepares the host and installs/configures required dependencies.
- **The launcher scripts** manage runtime startup, including the local LLM and Job Agent processes.
- **Puppet** is not part of the current setup; it may be considered later if configuration management needs to scale across multiple machines.

Ansible is not intended to replace the runtime launcher or to manage application processes.

See the [Ansible setup and configuration README](ansible/README.md) for:

- The Ansible project structure.
- Host and project variables.
- Installation and provisioning commands.
- Environment verification.
- Configuration assumptions and limitations.

From the repository root, the Ansible files are located in `ansible/`.

## Local AI analysis

A key project objective is to analyse job descriptions with a locally hosted language model instead of sending vacancy content to an external AI service.

### Current AI configuration

The inference server is managed separately from the Python application. Job Agent communicates with a local OpenAI-compatible API.

| Setting | Development configuration |
|---|---|
| Inference engine | llama.cpp |
| Model format | GGUF |
| Model selection | Configurable through local runtime/application configuration |
| API | OpenAI-compatible HTTP API |
| Local endpoint | `http://127.0.0.1:11437/v1/chat/completions` |

The model and inference server are managed separately from the Python application. The local runtime launcher is responsible for starting the required services and setting the environment variables used by Job Agent.

Model names and hardware requirements depend on the selected local configuration.

### Run the parser

Activate the project virtual environment first:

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

Check the available parser options:

```bash
python -m app.ai.job_parser --help
```

The parser workflow is designed to:

1. Retrieve job descriptions from SQLite.
2. Submit the information to the local LLM.
3. Request structured JSON extraction.
4. Validate the returned information.
5. Associate extracted facts with the original job.
6. Record evidence and importance.
7. Persist the results in the database.
8. Track parser execution.

### Example extracted information

The following is an illustrative example, not a record from a particular vacancy:

```text
category             value              importance
----------------------------------------------------
language             German             preferred
technical_skill      Python             must_have
technical_skill      Linux              must_have
technical_skill      Troubleshooting    preferred
technical_skill      Communication      preferred
```

The objective is to make job requirements queryable instead of leaving them buried in large blocks of text.

## AI analysis and job matching

**Status: Planned — extends the existing AI extraction component.**

The next major development step is to extend requirement extraction into a configurable and explainable job-analysis and matching system.

Extraction identifies what an employer is asking for. Matching compares those requirements against a candidate profile. Filtering and ranking then help identify which vacancies deserve attention.

These are separate responsibilities and should not be combined into a single opaque AI score.

### 1. Requirement extraction

Extract structured requirements from complete vacancy descriptions.

Expected information includes:

- Technical and professional skills.
- Technologies, tools and platforms.
- Professional experience.
- Education and certifications.
- Language requirements and proficiency levels.
- Job location and work arrangements.
- Contract type and employment conditions.
- Work authorisation requirements.
- Other relevant requirements.

**Current status:** Initial extraction is implemented. Further classification and validation improvements are planned.

### 2. Requirement validation and classification

Extracted information must be validated and classified before it is used for matching.

| Classification | Meaning |
|---|---|
| Mandatory | Explicitly required by the employer |
| Preferred | Advantageous but not essential |
| Unspecified | Requirement importance is not clear |
| Unknown | Information is missing or could not be extracted |

The system should preserve supporting evidence from the original job description.

A missing requirement must not automatically be interpreted as a mismatch.

### 3. Candidate job profile

**Status: Planned**

Create a persistent, configurable profile describing the candidate's qualifications and employment preferences.

The profile should support:

| Profile category | Information |
|---|---|
| Job titles | Target roles and alternative titles |
| Skills | Technical and professional skills |
| Experience | Professional background and years of experience |
| Technologies | Operating systems, platforms, frameworks and tools |
| Languages | Language skills and proficiency |
| Education | Degrees and qualifications |
| Certifications | Professional certificates |
| Work authorisation | Employment eligibility and restrictions |
| Location | Preferred working locations |
| Transport | Configurable commuting requirements |
| Contract | Full-time, part-time, contract and freelance preferences |
| Work arrangement | On-site, hybrid and remote preferences |

The profile must be editable without changing application code.

### 4. Relevance scoring and matching

**Status: Planned**

Compare extracted vacancy requirements against the configured candidate profile.

The matching engine should:

- Compare technical and professional skills.
- Evaluate language requirements.
- Consider professional experience and qualifications.
- Check employment and work-authorisation constraints.
- Evaluate location and transport preferences.
- Distinguish mandatory requirements from preferred qualifications.
- Identify missing information and potential conflicts.
- Produce an explainable relevance score.

Matching should be configurable rather than hardcoded.

### 5. Vacancy filtering and ranking

**Status: Planned**

Apply configurable filters and rank vacancies based on their relevance.

Expected filtering capabilities:

- Job title and role category.
- Required technical skills.
- Language requirements.
- Location and working arrangement.
- Employment conditions and contract type.
- Work authorisation.
- Transport eligibility.
- Vacancy status and availability.

The system should distinguish:

- Confirmed match.
- Confirmed mismatch.
- Unknown or insufficient information.

Unknown information should remain visible for manual review instead of being treated as an automatic rejection.

### 6. Expected matching output

Each analysed vacancy should provide:

- Extracted requirements and supporting evidence.
- Mandatory and preferred criteria.
- Matching results against the configured profile.
- Relevance score and explanation.
- Missing information and potential conflicts.
- Recommendation category.

Example recommendation categories:

| Category | Meaning |
|---|---|
| High relevance | Strong match against the configured criteria |
| Review | Potential match, but some information requires verification |
| Low relevance | Significant mismatch against important criteria |

The final decision to apply remains under user control.

## Project structure

The application is being developed as a modular Python project. The exact structure may change as components evolve.

```text
job-agent/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── browser.py
│   ├── database.py
│   ├── sources/
│   │   ├── jobs_lu.py
│   │   └── jobs_lu_details.py
│   └── ai/
│       ├── __init__.py
│       ├── llama_client.py
│       └── job_parser.py
├── ansible/
│   ├── ansible.cfg
│   ├── inventory/
│   ├── group_vars/
│   ├── playbooks/
│   ├── roles/
│   ├── scripts/
│   └── README.md
├── config/
├── data/
│   ├── jobs_lu_latest.json
│   └── job_agent.db
├── scripts/
│   └── start.sh
├── requirements.txt
├── .gitignore
└── README.md
```

The `data/` directory may contain local database and collection output. Do not commit private or machine-specific data.

Future components should be added only when they have a clear responsibility. The project should avoid unnecessary modules, duplicated configuration and excessive architectural complexity.

## Development roadmap

Job Agent is under active development. The roadmap below reflects the intended implementation order and distinguishes current functionality from planned work.

### Phase 0 — Documentation and project organization

**Priority: Current**

- [ ] Review and maintain the main README.
- [ ] Document installation and configuration procedures.
- [ ] Verify and document actual application commands.
- [ ] Review and simplify the project folder structure.
- [ ] Add contribution guidelines.
- [ ] Remove obsolete or duplicated documentation.
- [ ] Document database backup and recovery.
- [ ] Consolidate overlapping roadmap tasks and issues.

### Phase 1 — Browser automation and vacancy collection

- [x] Python application foundation.
- [x] Debian Linux development environment.
- [x] Playwright integration.
- [x] Chromium execution.
- [x] Browser diagnostics.
- [x] Jobs.lu integration.
- [x] Initial job listing collection.
- [x] Job detail extraction.
- [x] Pagination support.
- [ ] Verify pagination completeness and collection consistency.
- [ ] Improve handling of unavailable or changed vacancies.

### Phase 2 — Database and vacancy management

- [x] SQLite integration.
- [x] Persistent job records.
- [x] Source-specific job identification.
- [x] Database indexing.
- [x] Structured job facts.
- [x] Parser execution tracking.
- [ ] Improve duplicate detection and listing updates.
- [ ] Preserve full job description history.
- [ ] Track vacancy availability and lifecycle.
- [ ] Distinguish similar vacancies using source and external job identifiers.
- [ ] Improve search and filtering.

### Phase 3 — AI analysis and job matching

**Partially implemented: extraction exists; matching is planned.**

- [x] llama.cpp integration.
- [x] Local inference API.
- [x] Python LLM client.
- [x] Initial AI job parser.
- [x] Structured information extraction.
- [x] Database-backed extracted facts.
- [ ] Improve requirement classification.
- [ ] Improve evidence validation and provenance.
- [ ] Configure persistent candidate job profile.
- [ ] Maintain skills and qualifications inventory.
- [ ] Configure mandatory and preferred criteria.
- [ ] Implement job relevance scoring.
- [ ] Implement CV-to-job and profile-to-job matching.
- [ ] Implement configurable vacancy filtering.
- [ ] Generate ranked job shortlists.
- [ ] Provide explainable recommendations.
- [ ] Implement skills-gap analysis.

### Phase 4 — Application and document management

**Status: Planned**

- [ ] Create application records linked to individual vacancies.
- [ ] Record the actual application submission date.
- [ ] Track vacancy selection and application preparation.
- [ ] Implement application status management.
- [ ] Record status changes and application history.
- [ ] Track acknowledgements and interviews.
- [ ] Track technical tests and offers.
- [ ] Preserve submitted CV versions.
- [ ] Preserve submitted cover-letter versions.
- [ ] Store document checksums and submission history.
- [ ] Link applications to the relevant job description version.
- [ ] Support multiple submissions for the same vacancy.

### Phase 5 — Workflow, automation and reporting

**Status: Planned**

- [ ] Define a consistent end-to-end workflow.
- [ ] Add simple commands for updating and processing vacancies.
- [ ] Add job-search and shortlist views.
- [ ] Implement application pipeline views.
- [ ] Export jobs and applications to Excel/CSV.
- [ ] Generate Markdown and ASCII summaries.
- [ ] Export application history and statistics.
- [ ] Include document references and vacancy links in reports.
- [ ] Add scheduled collection and notifications.
- [ ] Add end-to-end regression tests.
- [ ] Add database backup and recovery procedures.

### Supporting components

The following capabilities support several workflow stages. They are not necessarily separate applications or services.

| Component | Purpose | Status |
|---|---|---|
| Vacancy lifecycle | Track active, expired, closed and unknown vacancy states | Planned |
| Stable job identity | Preserve source IDs and distinguish similar vacancies | Partial / verify |
| Description snapshots | Preserve historical vacancy descriptions | Planned |
| Evidence and provenance | Retain source text and extraction history | Partial / extend |
| Configuration management | Store profiles, filters and matching criteria | Planned |
| Document versioning | Preserve immutable CV and cover-letter versions | Planned |
| Transport eligibility | Evaluate configurable commuting constraints | Planned |
| Error handling and retry | Handle processing failures without losing existing data | Partial / extend |
| Automated testing | Validate the workflow using isolated test data | Planned |
| Backup and recovery | Protect and restore application data | Planned |

### Application tracking data model

Application management must preserve the history of the recruitment process rather than only storing the current status.

The planned application record should distinguish the following dates:

| Field | Purpose |
|---|---|
| `date_found` | Date the vacancy was discovered |
| `date_selected` | Date the vacancy was selected |
| `date_applied` | Actual date the application was submitted |
| `date_acknowledged` | Date an acknowledgement was received |
| `date_interview` | Interview date, with multiple events supported |
| `date_closed` | Date the application process ended |

The application date must remain empty until submission is confirmed.

Every status change should create a history event with a date and optional notes.

Planned application statuses include:

- New
- Under review
- Interested
- Not suitable
- Preparing
- Applied
- Acknowledged
- Interview
- Technical test
- Offer
- Accepted
- Rejected
- Withdrawn
- Cancelled
- No response

### Document versioning and data integrity

CVs and cover letters submitted to employers must be preserved as historical records.

Planned requirements:

- Keep immutable copies of submitted documents.
- Record document paths, submission dates and SHA-256 checksums.
- Never overwrite a previously submitted CV or cover letter.
- Record a new submission event when an updated document is sent.
- Link each application to the exact document versions used.
- Preserve the relevant vacancy description version.

SQLite remains the source of truth. Excel and other report formats are intended for export, not as the primary editing interface.

## Design principles

### Linux first

The project is developed natively on Debian GNU/Linux. The goal is to keep the application lightweight and avoid unnecessary infrastructure dependencies.

### Local AI first

Local inference through llama.cpp provides control over model selection, data processing and infrastructure. The architecture should remain flexible enough to support alternative local models and inference engines.

### Modular development

Browser automation, database operations, AI processing and workflow orchestration should remain independent components. This makes experimentation and technology replacement easier.

### Data integrity

Vacancy descriptions, extracted evidence, application history and submitted documents should remain traceable. Historical records must not be silently overwritten.

### Explainable analysis

AI should provide structured information, supporting evidence and understandable matching results. Unknown information must be distinguished from confirmed mismatches.

### Human in control

AI should assist with research, analysis and decision-making. Final job selection, applications and professional communications should remain under human control.

### Responsible automation

Job collection should respect applicable legislation, website terms, rate limits and privacy requirements.

## Contributing

**Job Agent is open to developers, students, IT professionals and anyone interested in learning through practical development.**

You do not need to be an experienced Python developer to participate. Contributions can include code, documentation, tests, ideas, research or feedback.

### Areas where contributions are welcome

| Area | Technologies and skills |
|---|---|
| Backend development | Python, SQL, SQLite |
| Browser automation | Playwright, Chromium |
| Artificial intelligence | LLMs, llama.cpp, prompt engineering |
| Data engineering | JSON, data processing, validation |
| Infrastructure | Linux, networking, DevOps, Ansible |
| Testing | Python testing, debugging |
| Documentation | Markdown, technical writing |
| Ideas and research | Recruitment intelligence, UX, analytics |

### How to participate

1. Explore the repository.
2. Check existing issues and identify areas for improvement.
3. Suggest features or report bugs.
4. Fork the repository and experiment.
5. Submit pull requests and participate in technical discussions.

The objective is not simply to develop another application. It is to create an environment where people can learn, experiment, exchange knowledge and build something useful together.

## Security

Never commit:

- Passwords or API tokens.
- Authentication credentials.
- Private candidate information.
- Personal application documents.
- Local environment files.
- Private database contents.

Keep development data and secrets outside version control.

## Author

**Igor Gavelyuk**

DevOps Engineer | Linux & Infrastructure | Automation | AI

- GitHub: [github.com/gavelWeb](https://github.com/gavelWeb)
- LinkedIn: [linkedin.com/in/gavelyuk](https://www.linkedin.com/in/gavelyuk/)

## License

No license has been specified in this README. Check the repository for licensing information before redistributing or reusing the code.

---

*Built on Debian. Developed with Python. Powered by local AI. Open to collaboration.*

**Job Agent — from collecting job opportunities to understanding them.**
