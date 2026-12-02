# Job Agent

### Native Linux Job Search Automation & AI-Assisted Recruitment Intelligence

[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Browser-Playwright-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/python/)
[![Platform](https://img.shields.io/badge/Platform-Debian%20Linux-A81D33?logo=debian&logoColor=white)](https://www.debian.org/)
[![Chromium](https://img.shields.io/badge/Browser-Chromium-4285F4?logo=googlechrome&logoColor=white)](https://www.chromium.org/)
[![Status](https://img.shields.io/badge/Status-Active%20Development-orange)](https://github.com/gavelWeb/job-agent)
[![License](https://img.shields.io/badge/License-Not%20Specified-lightgrey)](https://github.com/gavelWeb/job-agent)

**Job Agent** is a Python-based job-search automation project built natively for Debian GNU/Linux.

It combines browser automation, structured job-data collection, and a modular architecture intended to evolve into an AI-assisted recruitment intelligence platform.

The goal is simple:

**Find relevant opportunities, collect structured information, reduce repetitive work, and make better-informed career decisions.**

The project is developed as a native Linux application, without requiring Docker or a cloud-based browser automation service.

---

## Overview

Job Agent is designed to automate repetitive stages of the job-search process.

The current development focuses on browser automation and job-data collection. Future development will introduce persistent storage, local AI processing, and workflow orchestration.

### Core objectives

- Automate job-board navigation and information collection.
- Extract structured job descriptions and metadata.
- Maintain reusable job-search workflows.
- Reduce duplicate opportunities and repetitive manual research.
- Introduce local AI-assisted job classification and relevance analysis.
- Build an extensible foundation for automated job-search pipelines.

## Architecture

The project follows a modular, Python-first architecture.

```text
                    JOB AGENT
                        |
                        v
              +-------------------+
              |   Python Core     |
              |  app.main         |
              +-------------------+
                        |
             +----------+----------+
             |                     |
             v                     v
      +-------------+       +-------------+
      | Browser     |       | Configuration|
      | Automation  |       |             |
      | Playwright  |       | config/     |
      +-------------+       +-------------+
             |
             v
      +----------------+
      | Chromium       |
      | Browser Engine |
      +----------------+
             |
             v
      +----------------+
      | Job Platforms  |
      | Web Interfaces |
      +----------------+
             |
             v
      +----------------+
      | Job Data       |
      | Collection     |
      +----------------+
             |
             v
      +----------------+
      | Data Storage   |
      | JSON / SQLite  |
      +----------------+

       FUTURE INTEGRATIONS
       -------------------
       Ollama  - Local AI processing
       SQLite  - Persistent job database
       n8n     - Workflow orchestration
```

*The diagram illustrates the intended architecture, not a claim that every integration is already implemented.*

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Runtime | Python | Application logic |
| Browser automation | Playwright | Browser interaction |
| Browser engine | Chromium | Web navigation |
| Operating system | Debian GNU/Linux | Native execution |
| Configuration | python-dotenv | Environment configuration |
| HTTP | Requests | HTTP communication |
| Data | JSON | Current structured data artifacts |
| Database | SQLite | Planned persistent storage |
| Local AI | Ollama | Planned AI integration |
| Automation | n8n | Planned workflow orchestration |

## Requirements

- Debian GNU/Linux or a compatible Linux distribution.
- Python 3.13 or newer.
- Git.
- Chromium browser support through Playwright.
- Internet connectivity for accessing job platforms.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/gavelWeb/job-agent.git

cd job-agent
```

### 2. Create a Python virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the environment

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### 5. Install the Playwright Chromium browser

```bash
python -m playwright install chromium
```

If required system libraries are missing, consult the official Playwright Linux installation documentation.

## Running the Application

### Browser test

Run the browser automation module independently:

```bash
python -m app.browser
```

This allows browser functionality to be tested separately from the main application.

### Main application

Start Job Agent:

```bash
python -m app.main
```

### Development mode

Activate the virtual environment before running application commands:

```bash
source .venv/bin/activate
```

## Project Structure

```text
job-agent/
│
├── app/
│   ├── browser.py          # Browser automation
│   └── main.py             # Application entry point
│
├── config/                 # Application configuration
│
├── data/                   # Job-search data and artifacts
│
├── scripts/                # Development and utility scripts
│
├── .gitignore
├── requirements.txt
└── README.md
```

The structure will evolve as application modules become more independent.

## Development Roadmap

The project is under active development. The roadmap separates the existing foundation from planned capabilities.

### Phase 1 — Browser Automation

- [x] Python application foundation.
- [x] Native Debian development environment.
- [x] Playwright integration.
- [x] Chromium browser execution.
- [x] Separate browser test entry point.
- [ ] Expand reusable browser automation components.
- [ ] Improve error handling and logging.

### Phase 2 — Job Data Management

- [x] Initial structured job-data collection.
- [ ] Standardized job data schema.
- [ ] SQLite database integration.
- [ ] Duplicate detection.
- [ ] Job history and status tracking.
- [ ] Search and filtering capabilities.

### Phase 3 — Local Artificial Intelligence

- [ ] Ollama integration.
- [ ] Local LLM-based job-description analysis.
- [ ] Skills and technology extraction.
- [ ] Job relevance scoring.
- [ ] CV-to-job matching.
- [ ] Explainable recommendations.
- [ ] Application preparation assistance.

### Phase 4 — Workflow Automation

- [ ] n8n integration.
- [ ] Scheduled job searches.
- [ ] Automated data ingestion.
- [ ] Notifications for relevant opportunities.
- [ ] Workflow monitoring.
- [ ] Integration with external services through authorized APIs.

### Phase 5 — Recruitment Intelligence

- [ ] Unified job-search dashboard.
- [ ] Historical market analysis.
- [ ] Skills-gap analysis.
- [ ] Employer and industry research.
- [ ] Application pipeline management.
- [ ] Personalized opportunity recommendations.

## Design Principles

### Linux First

The application is developed and executed directly on Debian GNU/Linux.

No mandatory Docker infrastructure, remote browser service, or cloud AI subscription is required for the initial application.

### Local Processing

Future AI capabilities are intended to use locally hosted models through Ollama wherever practical.

This approach provides greater control over data, processing, and infrastructure.

### Modular Architecture

Browser automation, data processing, persistence, AI analysis, and workflow orchestration should remain independent components.

This makes it easier to replace individual technologies without redesigning the entire application.

### Automation with Human Oversight

Automation should support decision-making, not replace it.

Job applications, professional communications, and other consequential actions should remain under human control.

### Responsible Data Collection

The project should respect website terms of service, robots policies where applicable, rate limits, privacy requirements, and applicable legislation.

Authentication credentials, API tokens, and personal information must never be committed to the repository.

## Security

Sensitive configuration should be stored outside source control.

The repository excludes common local development artifacts, including:

- Python virtual environments.
- Environment files.
- Application logs.
- Local SQLite databases.
- Python cache files.

Use environment variables or local configuration files for secrets.

Never publish access tokens, OAuth credentials, passwords, or private application data.

## Development Environment

The project is developed on Debian GNU/Linux using:

- Native Python virtual environments.
- Playwright and Chromium.
- Git for version control.
- Local development tools.
- An extensible foundation for local AI infrastructure.

The intention is to keep the application lightweight, transparent, reproducible, and independently maintainable.

## Contributing

This project is actively evolving.

Suggestions, technical discussions, bug reports, and contributions are welcome.

Before submitting changes:

1. Test the affected functionality.
2. Keep modules focused and maintainable.
3. Avoid introducing unnecessary infrastructure dependencies.
4. Never commit credentials or personal data.
5. Update documentation when changing application behavior.

## Author

**Igor Gavelyuk**

DevOps Engineer | Linux & Infrastructure | Automation | AI

- GitHub: [@gavelWeb](https://github.com/gavelWeb)
- LinkedIn: [linkedin.com/in/gavelyuk](https://www.linkedin.com/in/gavelyuk/)

---

*Built on Debian. Powered by Python. Designed for automation. Evolving towards local AI.*

**Job Agent — from searching for jobs to understanding opportunities.**
