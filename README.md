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
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Configuration management with Ansible](#configuration-management-with-ansible)
- [Local AI analysis](#local-ai-analysis)
- [Project structure](#project-structure)
- [Roadmap](#roadmap)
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
- Potential compatibility with a candidate's profile.

Job Agent aims to collect this information and make it structured and searchable. Rather than relying only on keyword matching, the project uses local AI models to extract relevant facts from complete job descriptions.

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

**Data and database**
- Structured vacancy collection and JSON export.
- SQLite storage for persistent job records.
- Source-specific and external job identifiers.
- Database indexing and structured job facts.
- Parser execution records.

**Local AI**
- llama.cpp inference server integration.
- OpenAI-compatible local API.
- Qwen3-8B GGUF model integration.
- Python client for communication with the local model.
- Initial parser for extracting structured information from job descriptions.

### AI extraction fields

The parser is designed to extract information such as:

| Category | Examples |
|---|---|
| Skills | Technical and professional skills |
| Technology | Frameworks, languages and platforms |
| Responsibilities | Expected duties |
| Experience | Required professional experience |
| Language | Required languages |
| Education | Educational requirements |
| Certification | Professional certificates |
| Contract | Employment conditions |
| Location | Job location |
| Other | Additional relevant requirements |

Extracted facts are associated with their source job and can include importance and supporting evidence.

The parser supports processing an individual job or a limited number of records from the command line.

### Current development focus

Current work focuses on improving extraction reliability, handling long job descriptions, validating structured model responses and ensuring consistent database persistence.

The individual components are operational, but the complete end-to-end recruitment intelligence workflow is still under development. The roadmap below distinguishes implemented functionality from planned work.

## Architecture

The application is organised around a Python core, browser-based collection, SQLite persistence and a local AI analysis component.

```text
                         JOB AGENT
                             |
                             v
                    +------------------+
                    |    Python Core   |
                    |     app.main     |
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
      | Qwen3-8B GGUF  |
      +----------------+
              |
              v
      +----------------+
      | Structured job |
      | facts/evidence |
      +----------------+
```

*This diagram shows the current application components and intended data flow. Full end-to-end orchestration is still evolving.*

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
| Language model | Qwen3-8B GGUF | Job-description analysis |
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

Use the project startup script:

```bash
./scripts/start.sh
```

Alternatively, start the Python application directly from the activated virtual environment:

```bash
python -m app.main
```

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

| Setting | Current development configuration |
|---|---|
| Inference engine | llama.cpp |
| Model | Qwen3-8B |
| Model format | GGUF |
| Quantization | Q4_K_M |
| API | OpenAI-compatible HTTP API |
| Default endpoint | `http://127.0.0.1:8080` |

The model and inference server are managed separately from the Python application. The local runtime launcher is responsible for starting the required services and setting the environment variables used by Job Agent.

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
category       value             importance
------------------------------------------------
language       German            preferred
technology     Python            required
technology     Linux             required
skill          Troubleshooting   required
skill          Communication     preferred
```

The objective is to make job requirements queryable instead of leaving them buried in large blocks of text.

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

## Development roadmap

Job Agent is under active development. The checklist below reflects the current project direction.

### Phase 1 — Browser automation

- [x] Python application foundation.
- [x] Debian Linux development environment.
- [x] Playwright integration.
- [x] Chromium execution.
- [x] Browser diagnostics.
- [x] Jobs.lu integration.
- [x] Initial job listing collection.
- [x] Job detail extraction.

### Phase 2 — Database and data management

- [x] SQLite integration.
- [x] Persistent job records.
- [x] Unique job identification by source.
- [x] Database indexing.
- [x] Structured job facts.
- [x] Parser execution tracking.
- [ ] Improved duplicate and change detection.
- [ ] Job history and status management.
- [ ] Advanced search and filtering.

### Phase 3 — Local AI integration

- [x] llama.cpp integration.
- [x] Local inference API.
- [ ] ~Qwen3-8B GGUF integration.~
- [x] Python LLM client.
- [x] Initial AI job parser.
- [x] Structured information extraction.
- [x] Database-backed extracted facts.
- [ ] Improved long-document handling.
- [ ] More robust JSON validation and recovery.
- [x] Extraction quality evaluation.
- [ ] Job relevance scoring.
- [ ] CV-to-job matching.
- [ ] Explainable recommendations.

### Phase 4 — Recruitment intelligence

- [ ] Candidate profile management.
- [ ] Skills inventory.
- [ ] Skills-gap analysis.
- [ ] Job compatibility assessment.
- [ ] Employer and industry research.
- [ ] Historical job-market analysis.
- [ ] Personalised opportunity recommendations.

### Phase 5 — Automation and user interface

- [ ] Scheduled job collection.
- [ ] Additional job-board integrations.
- [ ] Workflow integration.
- [ ] Opportunity notifications.
- [ ] Recruitment intelligence dashboard.
- [ ] Application pipeline management.
- [ ] Reporting and analytics.

## Design principles

### Linux first

The project is developed natively on Debian GNU/Linux. The goal is to keep the application lightweight and avoid unnecessary infrastructure dependencies.

### Local AI first

Local inference through llama.cpp provides control over model selection, data processing and infrastructure. The architecture should remain flexible enough to support alternative local models and inference engines.

### Modular development

Browser automation, database operations, AI processing and workflow orchestration should remain independent components. This makes experimentation and technology replacement easier.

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
