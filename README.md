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

## Candidate Search Profile & Matching Policy

The search is personalized for a candidate transitioning from production coordination, costing and operational analytics into commercial IT and AI engineering. The Manager Agent retrieves the candidate profile and active preferences from PostgreSQL through MCP before delegating the search. The following profile documents the intended search configuration; the database remains the source of truth for each run.

### Target positions

| Priority / track | Target roles |
| --- | --- |
| AI / ML / Data Science | Trainee or Junior AI Engineer, Machine Learning Engineer, Data Scientist, Computer Vision Engineer, GenAI / LLM / RAG Engineer, AI Automation Specialist, Python Developer (AI / data) |
| Data Analytics / BI | Junior Data Analyst, Junior BI Analyst, Junior Business Analyst, Junior Power BI Developer, Reporting Specialist, Excel Specialist, Operations Analyst, Data Quality Analyst |
| Data Engineering | Trainee / Junior Data Engineer, Junior ETL Developer, Junior Data Architect |
| Procurement / Planning | Junior Buyer, Operational Buyer, Procurement Coordinator, Production Planner |
| Creative technology | Motion Designer, Graphic Designer, Generative AI Designer |
| UAV / Drone operations | Drone Operator, UAV-related technical and training roles |
| QA Automation | Trainee / Junior QA Automation Engineer, Python Automation Tester, Junior Test Automation Engineer |
| Production / Operations | Production Coordinator, Process Coordinator, Operational Coordinator |

### Candidate skills used for matching

| Competency area | Evidence and skills |
| --- | --- |
| Python and data analysis | Python, Pandas, NumPy, data cleaning, validation, exploratory analysis, Plotly, Dash |
| SQL and databases | PostgreSQL, JOIN, GROUP BY, HAVING, CASE, DDL, transactions, views, indexes, SQL functions, psycopg; CTEs, subqueries and window functions are being developed |
| BI and reporting | Advanced Excel, formulas, pivot tables, conditional formatting, Power BI, DAX, data modeling, KPI reporting and data quality; Power Query skills are being developed |
| Machine learning | scikit-learn, XGBoost, regression, classification, feature engineering, model evaluation |
| Deep learning / Computer Vision | PyTorch, TensorFlow/Keras, CNN, ResNet18, transfer learning, OpenCV, YOLO, MediaPipe |
| LLM / AI automation | RAG, embeddings, FAISS, retrieval, reranking, Bielik, Ollama, Transformers, Claude, MCP, multi-agent workflow prototype |
| Software engineering | Git, GitHub, Docker, Flask, FastAPI, REST APIs; pytest fundamentals in progress |
| Cloud / Data Engineering | BigQuery, Spark and Databricks exposure through training, not commercial experience |
| Business and operations | Production coordination, costing, supplier quotation comparison, quality control, Jira, Excel-based tracking of over 3,000 production jobs |
| Creative / UAV | DTP, Adobe, CorelDRAW, ComfyUI, generative image workflows, video post-production, A1/A3 drone certification |
| Languages | Polish (native), English (B1, progressing toward B2) |

### Strict acceptance criteria

> [!IMPORTANT]
> **Only job offers with a matching score strictly above 80% qualify for the final report.** An offer scoring exactly 80% is rejected. The threshold must never be lowered to fill a report. If no offer qualifies, return an empty shortlist.

![Matching threshold](https://img.shields.io/badge/Matching%20threshold-%3E%2080%25-brightgreen)

- **Location:** prioritize remote work in Poland and hybrid or on-site roles in Krakow, according to active candidate preferences.
- **Seniority:** prioritize trainee and junior IT roles; consider other levels only when genuinely compatible with the candidate's experience. Exclude Senior, Lead, Principal and Staff roles.
- **Mandatory requirements:** reject essential qualification mismatches even if the numerical score exceeds 80%.
- **Availability:** verify that listings are active; exclude duplicates and previously submitted applications using available history.
- **Compensation:** target approximately PLN 6,000 net per month; an initial commercial IT role around PLN 5,000 net may be acceptable with mentoring and genuine development opportunities. Unknown salary is flagged rather than invented.
- **Evidence:** distinguish professional experience, portfolio projects, course exposure and skills still being learned. Never invent qualifications.
- **Ranking:** sort qualifying offers by descending match score and provide evidence-based strengths, gaps, work mode, salary if disclosed, mentoring opportunities and direct application links.

The Job Analysis Agent applies these rules after collection. Matching scores are heuristic assessments of suitability, not hiring probabilities. The Manager Agent returns only qualifying offers for human review; no application is submitted automatically.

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

**CV preview — pages 1 and 2**

<p align="center">
  <img src="docs/pdf_cv/p1.png" alt="CV preview — page 1" width="48%">
  <img src="docs/pdf_cv/p2.png" alt="CV preview — page 2" width="48%">
</p>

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
