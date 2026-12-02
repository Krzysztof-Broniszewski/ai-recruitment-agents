# AI Recruitment Agents

**Multi-agent recruitment automation powered by Python, PostgreSQL, MCP and Claude.**

![Python](https://img.shields.io/badge/Python-3.12-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791)
![Docker](https://img.shields.io/badge/Docker-Containerization-2496ED)
![MCP](https://img.shields.io/badge/MCP-Tool%20Integration-purple)
![Status](https://img.shields.io/badge/Status-In%20Development-orange)

## Overview

AI Recruitment Agents is a portfolio project designed to automate and coordinate the job search process using specialized AI agents. It combines browser-based job discovery, candidate profiling, SQL-backed configuration, AI-assisted matching, tailored CV generation and application tracking.

The objective is to reduce repetitive manual work while keeping the candidate in control of application decisions. The project is under active development; the demonstrations below document the workflow described for the current prototype.

## Architecture

```mermaid
flowchart TD
    U[Candidate] --> M[Manager Agent]
    M --> C[Job Collector Agent]
    M --> A[Job Analysis Agent]
    M --> V[CV Generator Agent]
    M --> T[Application Tracker Agent]
    C --> B[Chrome / Job Portals]
    C --> API[Job Source APIs]
    M --> MCP[MCP / Python Tools]
    C --> MCP
    A --> MCP
    V --> MCP
    T --> MCP
    MCP --> DB[(PostgreSQL in Docker)]
    V --> PDF[PDF CV]
    A --> U
    U -->|Application confirmation| T
```

*Conceptual architecture: the diagram describes the intended responsibilities and integrations, not a guarantee that every connection is fully implemented.*

| Component | Responsibility |
| --- | --- |
| Manager Agent | Coordinates the workflow and delegates tasks to specialized agents. |
| Job Collector Agent | Collects active job offers from configured sources using APIs or browser integration. |
| Job Analysis Agent | Compares job requirements with the candidate profile and ranks relevant offers. |
| CV Generator Agent | Produces a tailored CV based on verified candidate information and job requirements. |
| Application Tracker Agent | Records confirmed applications and verifies stored data. |
| MCP / Python tools | Connect agents to application functions and database operations. |
| PostgreSQL | Stores candidate data, preferences, job sources, search history and application records. |

## Technology Stack

| Area | Technologies |
| --- | --- |
| Programming | Python 3.12, SQL |
| Database | PostgreSQL, pgAdmin |
| Infrastructure | Docker, Docker Desktop |
| AI orchestration | Claude, specialized subagents, Model Context Protocol (MCP) |
| Job discovery | Chrome integration, external job APIs |
| Development | Git, GitHub, Conda |
| Documents | PDF CV generation |

## Workflow Demonstration

### 1. Infrastructure and development environment

The PostgreSQL database runs inside a Docker container. The Python environment provides the runtime for the project's tools and services.

![Docker PostgreSQL container](docs/screenshots/docker.png)

![Python environment and console](docs/screenshots/venv%20console.png)

### 2. Database structure and configuration

The relational database provides persistent storage for recruitment-related information. Separating configuration from application logic makes it possible to manage candidate preferences and job sources without hardcoding them into the search prompt.

**Database schemas and tables**

![Database structure](docs/screenshots/02-database-structure.png)

**Entity relationship diagram**

![Database ERD](docs/screenshots/database-erd.png)

**Job source configuration**

![Job sources](docs/screenshots/job_sources.png)

The source configuration includes activation flags, priorities and last-search timestamps. Database roles are intended to separate read access from authorized write operations. Activating a source does not by itself implement its collector.

### 3. Manager Agent and task delegation

The workflow starts with a natural-language instruction. The Manager Agent retrieves candidate information, coordinates specialized subagents and requests a ranked report of suitable offers.

![Manager Agent and subagent workflow](docs/short_movies/cloude_basic_query.gif)

### 4. Browser-based job discovery

The following demonstrations show the Chrome integration used to browse job listings and inspect individual offers on Pracuj.pl.

**Job search — part 1**

![Chrome job search part 1](docs/short_movies/chrome_1_prev.gif)

**Job search — part 2**

![Chrome job search part 2](docs/short_movies/chrome_2_prev.gif)

Browser operations remain subject to the integration's permission controls.

### 5. AI-assisted matching and ranking

Collected offers are evaluated against the candidate's actual skills, experience, preferences and mandatory requirements. The demonstrated search uses a matching threshold strictly above 80%.

The matching policy excludes senior-level roles, essential qualification mismatches, duplicates and previously submitted applications where the relevant history is available. Scores are heuristic assessments, not probabilities of receiving an offer.

**Search results**

![Ranked search results](docs/screenshots/result.png)

**Best matching offer**

![Best matching offer analysis](docs/screenshots/result_best_offer.png)

**Selected job listing**

![Selected job listing](docs/screenshots/BEST_OFFER.png)

**Application recommendation**

![AI application recommendation](docs/screenshots/result_best_offer_apply_recommendation.png)

The candidate reviews the recommendation and decides whether to apply. The workflow does not assume that a recommendation is a submitted application.

### 6. Tailored CV generation

The CV Generator Agent adapts the professional summary, skills and project ordering to the selected job offer while preserving the candidate's factual qualifications and reference layout.

**Polish CV generation report**

![CV generation report](docs/screenshots/cv_generator_raport.png)

**Example CV document:** [View PDF](docs/pdf_cv/Krzysztof_Broniszewski_CV_Ogolne_v3.pdf)

The linked general CV is a reference/example document; it should not be confused with the job-specific CV unless its contents confirm that relationship.

### 7. Application tracking and database verification

After the candidate confirms that an application has been submitted, the Application Tracker Agent records the application using the existing database schema. The intended behavior is to check for duplicates, update existing records where appropriate and retrieve the saved record for verification.

![Application Tracker demonstration](docs/short_movies/application_trucker.gif)

**Saved application record in PostgreSQL**

![Application database record](docs/screenshots/saver_record_application.png)

## Engineering Principles

- **Separation of responsibilities:** specialized agents handle distinct workflow stages.
- **Data-driven configuration:** candidate preferences and job source settings are stored in PostgreSQL.
- **Human oversight:** application decisions remain with the candidate.
- **Least privilege:** database operations should respect existing role permissions.
- **Data integrity:** avoid duplicate records and do not invent missing information.
- **Traceability:** retain search execution history and verify application records after writes.
- **Incremental discovery:** use last-search timestamps to reduce repeated searches; advance them only after successful completion.

## Project Structure

```text
ai-recruitment-agents/
├── .claude/
├── cv_documents/
├── data/
├── docs/
│   ├── pdf_cv/
│   ├── screenshots/
│   └── short_movies/
├── job_collector/
├── mcp_server/
└── README.md
```

## Running the Prototype

The project uses a local Python environment, Docker-hosted PostgreSQL and a configured Claude/MCP integration.

1. Start Docker Desktop and the existing PostgreSQL container.
2. Activate the project's Python environment.
3. Configure the database connection and MCP server using local credentials.
4. Check the candidate profile, preferences and enabled job sources.
5. Run the existing collector or initiate the Manager Agent workflow in Claude.
6. Review the matching report and verify any authorized database updates.

For the Python collector, the previously used entry point is:

```bash
python -m job_collector.collector
```

Exact installation and configuration instructions should be maintained alongside the implementation as it evolves. Never commit database passwords, API keys or private candidate data.

## Roadmap

- Expand and test individual job portal integrations.
- Improve incremental collection, deduplication and search-run tracking.
- Refine matching rules and evaluation consistency.
- Extend automated tests for Python tools and database operations.
- Improve CV generation and application tracking validation.
- Reduce unnecessary browser calls through dedicated collection tools.
- Document reproducible installation and configuration steps.

## Author

**Krzysztof Broniszewski** — developing practical solutions in AI engineering, data analysis, Python, SQL and process automation.

[GitHub](https://github.com/Krzysztof-Broniszewski) · [LinkedIn](https://www.linkedin.com/in/krzysztof-b-602a45181/) · [Online CV](https://krzysztof-broniszewski.github.io/krzysztof-cv/)
