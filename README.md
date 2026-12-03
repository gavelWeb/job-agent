# Job Agent

### Linux-native job search automation and AI-powered recruitment intelligence

![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?logo=playwright&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![AI](https://img.shields.io/badge/AI-Local%20LLM-8A2BE2)
![Linux](https://img.shields.io/badge/Platform-Debian%20Linux-A81D33?logo=debian&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange)

**Job Agent** is an open-source Python project designed to automate job searching, collect structured vacancy information, and use locally hosted AI models to analyse employment opportunities.

The project combines browser automation, database engineering, local Large Language Models (LLMs), and modular Python development.

The objective is to build more than another job scraper.

It is an evolving recruitment intelligence tool that helps transform unstructured job descriptions into structured, searchable information.

**Find opportunities. Understand requirements. Identify skills. Make better career decisions.**

---

## Project vision

Searching for a job involves much more than finding vacancy links.

Every opportunity contains valuable information:

- Required technical skills and technologies.
- Professional experience and qualifications.
- Languages and communication requirements.
- Responsibilities and expectations.
- Employment conditions and location.
- Potential compatibility with a candidate's profile.

Job Agent aims to automate the collection and analysis of this information.

Rather than relying exclusively on keyword matching, the project uses local AI models to extract meaningful information from complete job descriptions.

An important design objective is to keep processing local, transparent and under the developer's control.

## Current development status

The project has progressed from an initial browser automation prototype into a database-backed application with an AI-powered analysis component.

### Implemented functionality

**1. Browser automation**

- Python-based application.
- Playwright integration.
- Chromium browser execution.
- Jobs.lu vacancy discovery.
- Job listing and detail-page inspection.
- Browser diagnostics and startup scripts.

**2. Job data collection**

- Jobs.lu integration.
- Structured vacancy collection.
- JSON data export.
- Job-detail extraction.
- Initial database ingestion workflow.

**3. Database infrastructure**

- SQLite database.
- Persistent job records.
- Unique source and external job identifiers.
- Database indexing.
- Structured job facts.
- Parser execution records.

**4. Local AI integration**

- llama.cpp inference server.
- OpenAI-compatible local API.
- Qwen3-8B GGUF model.
- Local inference without requiring a commercial AI API.
- Python AI client.

**5. AI-powered job analysis**

The AI parser processes job descriptions and extracts structured information, including:

| Category | Extracted information |
|---|---|
| Skills | Professional and technical skills |
| Technology | Frameworks, languages and platforms |
| Responsibilities | Expected duties |
| Experience | Required professional experience |
| Language | Required languages |
| Education | Educational requirements |
| Certification | Professional certificates |
| Contract | Employment conditions |
| Location | Job location |
| Other | Additional relevant requirements |

Extracted information is associated with its source job and includes importance and supporting evidence.

The parser supports processing individual jobs or multiple records through command-line arguments.

### Current development focus

The current priority is improving the reliability of AI extraction, handling long job descriptions, validating structured responses and refining database persistence.

The system is functional at the component level, but the complete automated recruitment intelligence workflow is still under development.

---

## Architecture

The project follows a modular Python architecture.

```text
                       JOB AGENT
                           |
                           v
                 +--------------------+
                 |    Python Core     |
                 |     app.main       |
                 +--------------------+
                           |
             +-------------+-------------+
             |                           |
             v                           v
      +--------------+            +--------------+
      | Browser      |            | Database     |
      | Automation   |            | Management   |
      | Playwright   |            | SQLite       |
      +--------------+            +--------------+
             |                           |
             v                           v
      +--------------+            +--------------+
      | Chromium     |            | job_agent.db |
      | Jobs.lu      |            |              |
      +--------------+            | jobs         |
             |                    | job_facts    |
             v                    | parser_runs  |
      +--------------+            +--------------+
      | Job Listings |
      | Job Details  |
      +--------------+
             |
             v
      +--------------+
      | Structured   |
      | Job Data     |
      +--------------+
             |
             v
      +--------------------+
      |     AI Engine      |
      | app.ai             |
      +--------------------+
             |
             v
      +--------------------+
      | Python LLM Client  |
      | llama.cpp          |
      +--------------------+
             |
             v
      +--------------------+
      | Qwen3-8B GGUF      |
      | Local Inference    |
      +--------------------+
             |
             v
      +--------------------+
      | Structured Job     |
      | Facts & Evidence   |
      +--------------------+
```

*The diagram represents the current application components and intended data flow. Full end-to-end orchestration is still evolving.*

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

## Getting started

### Requirements

- Debian GNU/Linux or compatible Linux distribution.
- Python 3.13 or newer.
- Git.
- Chromium support through Playwright.
- Internet connection for job collection.
- Local LLM infrastructure for AI-powered analysis.

AI inference requires additional hardware resources depending on the selected model and quantization.

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/gavelWeb/job-agent.git

cd job-agent
```

**2. Create a virtual environment**

```bash
python3 -m venv .venv
```

**3. Activate the environment**

```bash
source .venv/bin/activate
```

**4. Install dependencies**

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

**5. Install Chromium**

```bash
python -m playwright install chromium
```

### Start the application

Use the startup script:

```bash
./scripts/start.sh
```

Alternatively, start the Python application directly:

```bash
python -m app.main
```

## AI-powered job analysis

One of the main development milestones is the integration of a locally hosted language model.

Instead of sending job descriptions to an external AI service, Job Agent communicates with a local inference server.

### Current AI infrastructure

- Inference engine: llama.cpp.
- Model: Qwen3-8B.
- Model format: GGUF.
- Quantization: Q4_K_M.
- API: OpenAI-compatible HTTP endpoint.
- Default development endpoint: `http://127.0.0.1:8080`.

The local model provides the ability to analyse job descriptions while keeping inference within the local development environment.

### Running the parser

Analyse a specific database record:

```bash
python -m app.ai.job_parser --job-id 1
```

Process a limited number of jobs:

```bash
python -m app.ai.job_parser --limit 1
```

The parser is designed to:

1. Retrieve job descriptions from SQLite.
2. Submit the information to the local LLM.
3. Request structured JSON extraction.
4. Validate the returned information.
5. Associate extracted facts with the original job.
6. Record evidence and importance.
7. Persist the results in the database.
8. Track parser execution.

### Example of extracted information

A job description can be transformed into records such as:

```text
category       value             importance
------------------------------------------------
language       German            preferred
technology     Python            required
technology     Linux             required
skill          Troubleshooting   required
skill          Communication     preferred
```

This is an illustrative example of the structured output, not a complete record from a particular vacancy.

The intention is to make job requirements queryable instead of leaving them buried inside large blocks of text.

## Project structure

The application is being developed as a modular Python project.

```text
job-agent/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── browser.py
│   ├── database.py
│   │
│   ├── sources/
│   │   ├── jobs_lu.py
│   │   └── jobs_lu_details.py
│   │
│   └── ai/
│       ├── __init__.py
│       ├── llama_client.py
│       └── job_parser.py
│
├── config/
│
├── data/
│   ├── jobs_lu_latest.json
│   └── job_agent.db
│
├── scripts/
│   └── start.sh
│
├── requirements.txt
├── .gitignore
└── README.md
```

The structure will continue evolving as functionality is separated into independent modules.

## Development roadmap

Job Agent is under active development. The roadmap reflects both implemented components and future objectives.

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
- [x] Qwen3-8B GGUF integration.
- [x] Python LLM client.
- [x] Initial AI job parser.
- [x] Structured information extraction.
- [x] Database-backed extracted facts.
- [ ] Improved long-document handling.
- [ ] More robust JSON validation and recovery.
- [ ] Extraction quality evaluation.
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
- [ ] Personalized opportunity recommendations.

### Phase 5 — Automation and user interface

- [ ] Scheduled job collection.
- [ ] Additional job-board integrations.
- [ ] n8n workflow integration.
- [ ] Opportunity notifications.
- [ ] Recruitment intelligence dashboard.
- [ ] Application pipeline management.
- [ ] Reporting and analytics.

---

## Design principles

### Linux first

The project is developed natively on Debian GNU/Linux.

The goal is to keep the application lightweight and avoid unnecessary infrastructure dependencies.

### Local AI first

Local inference through llama.cpp provides control over model selection, data processing and infrastructure.

The architecture should remain flexible enough to support alternative local models and inference engines.

### Modular development

Browser automation, database operations, AI processing and workflow orchestration should remain independent components.

This makes experimentation and technology replacement easier.

### Human in control

AI should assist with research, analysis and decision-making.

Final job selection, applications and professional communications should remain under human control.

### Responsible automation

Job collection should respect applicable legislation, website terms, rate limits and privacy requirements.

Credentials and personal information must never be committed to the repository.

---

## Contributing

**This project is open to developers, students, IT professionals and anyone interested in learning through practical development.**

You do not need to be an experienced Python developer to participate.

Job Agent is an opportunity to work with real technologies, solve practical problems and improve your engineering skills.

### Areas where contributions are welcome

| Area | Technologies and skills |
|---|---|
| Backend development | Python, SQL, SQLite |
| Browser automation | Playwright, Chromium |
| Artificial intelligence | LLMs, llama.cpp, prompt engineering |
| Data engineering | JSON, data processing, validation |
| Infrastructure | Linux, networking, DevOps |
| Testing | Python testing, debugging |
| Documentation | Markdown, technical writing |
| Ideas and research | Recruitment intelligence, UX, analytics |

### How to participate

1. Explore the repository.
2. Check existing issues and identify areas for improvement.
3. Suggest new features or report bugs.
4. Fork the repository and experiment.
5. Submit pull requests and participate in technical discussions.

You can contribute code, documentation, tests, ideas or feedback.

The objective is not simply to develop another application. It is to create an environment where people can learn, experiment, exchange knowledge and build something useful together.

**Learn by doing. Improve your skills. Build something real.**

---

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

- GitHub: https://github.com/gavelWeb
- LinkedIn: https://www.linkedin.com/in/gavelyuk/

## License

No license has been specified yet. Check the repository for licensing information before redistributing or reusing the code.

---

*Built on Debian. Developed with Python. Powered by local AI. Open to collaboration.*

**Job Agent — from collecting job opportunities to understanding them.**
