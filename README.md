# Jira Release Evidence Agent

An AI-powered release evidence assessment agent built using **Python, LangGraph, LangChain, Jira Cloud, and Groq**.

The agent investigates Jira records, analyzes evidence from issue descriptions and comments, evaluates mandatory release requirements, and reviews proposed decisions before generating a structured assessment report.

The system uses Jira as its evidence source and combines programmatic retrieval, structured LLM analysis, validation, and independent review to assess release readiness.

## Features

- Jira Cloud REST API integration.
- LangChain-based Jira retrieval tools.
- Dataset-scoped evidence discovery.
- Retrieval of Jira issues, comments, and linked records.
- LLM-powered evidence analysis and evaluation.
- Structured decisions using Pydantic models.
- Independent assessment review stage.
- LangGraph workflow orchestration.
- Evidence references and investigation traces.
- Model token usage tracking.
- JSON-based assessment progress and report generation.
- Repeatable Jira issue, comment, and link import scripts.

## Architecture

The assessment workflow consists of five main stages:

1. **Investigation:** Retrieves the requirement and relevant linked Jira records, including comments.
2. **Evidence Analyst:** Extracts relevant facts, actors, roles, timestamps, scope information, verification results, and evidence references.
3. **Evidence Evaluator:** Evaluates the extracted evidence and proposes `PASS`, `FAIL`, or `INSUFFICIENT_EVIDENCE`.
4. **Assessment Reviewer:** Independently reviews the proposed decision for unsupported conclusions, missing evidence, and contradictions.
5. **Final Decision:** Applies validation and decision rules to produce the final requirement result.

LangGraph coordinates the workflow, while Python handles Jira retrieval, evidence validation, and final decision checks.

The workflow processes requirements individually to keep the investigation focused and manage model context and API usage.

## Jira Tool Calling and Evidence Retrieval

The agent integrates Jira through LangChain tools implemented in `jira_tools.py`.

| Tool | Purpose |
|---|---|
| `search_issues` | Finds assessment requirements and scoped Jira records. |
| `get_issue` | Retrieves an individual Jira issue. |
| `get_comments` | Retrieves comments associated with an issue. |
| `get_linked_issues` | Retrieves linked Jira records for evidence discovery. |

These tools communicate with Jira Cloud through its REST API.

The investigator uses the tools to retrieve relevant records, comments, and linked evidence. It follows Jira relationships to discover candidate evidence rather than passing the entire dataset to the LLM.

Python orchestrates the retrieval sequence and controls which evidence is passed to each LLM stage. This keeps model context focused on the relevant requirement and its supporting Jira records.

## Technology Stack

- Python
- LangGraph
- LangChain
- LangChain-Groq
- Pydantic
- Jira Cloud REST API
- Groq API

## Project Structure

```text
TYN/
├── tests/
│   ├── test_assessment_reviewer.py
│   ├── test_evidence_evaluator.py
│   ├── test_evidence_interpreter.py
│   ├── test_schemas.py
│   ├── test_targeted_reviews.py
│   ├── test_validator.py
│   └── test_workflow.py
│
├── main.py
├── workflow.py
├── state.py
├── schemas.py
├── investigator.py
├── jira_tools.py
├── jira_client.py
├── evidence_interpreter.py
├── evidence_evaluator.py
├── assessment_reviewer.py
├── evidence_validator.py
│
├── import_issues.py
├── import_comments.py
├── import_links.py
│
├── dataset.json
├── source_id_mapping.json
├── assessment_report.json
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Configuration

Create a `.env` file in the project root using `.env.example` as a template.

Required environment variables:

```env
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-jira-api-token

GROQ_API_KEY=your-groq-api-key
```

Never commit your actual `.env` file or API credentials.

## Installation

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```cmd
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Jira Dataset Import

The importer scripts support repeatable dataset ingestion.

Run them in this order:

```bash
python import_issues.py
python import_comments.py
python import_links.py
```

The importer preserves source record identifiers, comments, and relationships through the source ID mapping.

The assessment dataset uses the scope label:

```text
tyn-release-assessment-v2
```

Ensure the Jira project and dataset are configured correctly before running the importer.

The supplied dataset should only be included or redistributed where permitted.

## Running the Assessment

After Jira records have been imported and environment variables are configured, run:

```bash
python main.py
```

The application investigates the mandatory release requirements and generates JSON-based progress and assessment output.

The final report is written to:

```text
assessment_report.json
```

## Assessment Decision Rules

Each requirement receives one of three decisions:

- **PASS:** Applicable affirmative evidence satisfies the requirement.
- **FAIL:** Applicable evidence demonstrates that the requirement has failed or been violated.
- **INSUFFICIENT_EVIDENCE:** Evidence is missing, inconclusive, or does not establish the required scope.

Overall release status:

- **READY:** Every mandatory requirement passes.
- **NEEDS_REVIEW:** No mandatory requirement fails, but at least one has insufficient evidence.
- **BLOCKED:** At least one mandatory requirement fails.

Missing evidence is not automatically treated as proof of failure.

## Assessment Scope

The assessment targets:

| Field | Target |
|---|---|
| Release | R2.4 |
| Commit | b7a91f2 |
| Service | atlas-assistant |
| Environment | production |
| Prompt version | p7 |

Jira is the sole evidence source used by the assessment agent. External URLs and unrelated records are not treated as release evidence.

## Testing

The `tests/` directory contains tests covering:

- Assessment reviewer
- Evidence evaluator
- Evidence analyst
- Pydantic schemas
- Evidence validator
- Assessment workflow
- Targeted review scenarios

Install pytest if it is not already available:

```bash
pip install pytest
```

Run the test suite from the project root:

```bash
python -m pytest tests/
```

**Note:** Some integration tests require valid Jira and Groq credentials. LLM-based tests may make API calls and consume tokens. Review individual test files before running them if you want to avoid additional API usage.

## Assessment Output

The generated `assessment_report.json` contains:

- Requirement-level decisions.
- Proposed assessments and review results.
- Supporting and contradicting evidence references.
- Evidence gaps and reasoning.
- Investigation traces.
- Model token usage where available.
- Overall release status.

The submitted assessment report records the outcome of the executed assessment. The overall result is **BLOCKED** because mandatory requirements received failing decisions.

## Limitations

- Assessment quality depends on the completeness and accuracy of Jira evidence.
- LLM outputs are subject to structured-output and validation checks.
- Missing evidence is not automatically treated as proof of failure.
- The system does not independently verify facts outside Jira.
- Token usage and execution time depend on the model API and retrieval workload.

## AI Assistance Disclosure

AI assistance was used during development for implementation guidance, code review, debugging, schema refinement, and documentation. The application integration, workflow implementation, testing, and assessment execution were carried out as part of this project.
