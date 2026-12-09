\# Jira Release Evidence Agent



An AI-powered release evidence assessment agent built using Python, LangGraph, LangChain, Jira Cloud, and Groq.



The agent investigates Jira records, analyzes evidence from issue descriptions and comments, evaluates release requirements, and reviews proposed decisions before generating a structured assessment report.



\## Features



\- Jira Cloud REST API integration.

\- LangChain tool-based Jira retrieval.

\- Dataset-scoped evidence discovery.

\- Retrieval of Jira issues, comments, and linked records.

\- LLM-powered evidence analysis.

\- Structured assessment decisions using Pydantic.

\- Independent assessment review stage.

\- LangGraph workflow orchestration.

\- Evidence references and investigation traces.

\- Model token usage tracking.

\- Checkpoint-based execution and JSON report generation.

\- Repeatable Jira issue, comment, and link import scripts.



\## Architecture



The assessment workflow consists of five main stages:



1\. \*\*Investigation:\*\* Retrieves the requirement and relevant linked Jira records, including comments.

2\. \*\*Evidence Analyst:\*\* Extracts relevant facts, scope information, verification results, and evidence references.

3\. \*\*Evidence Evaluator:\*\* Proposes PASS, FAIL, or INSUFFICIENT\_EVIDENCE.

4\. \*\*Assessment Reviewer:\*\* Reviews the proposed decision for unsupported conclusions, missing evidence, and contradictions.

5\. \*\*Final Decision:\*\* Validates the assessment and produces the final requirement result.



LangGraph coordinates the workflow, while Python handles Jira retrieval, evidence validation, and final decision checks.



\## Jira Tool Calling and Evidence Retrieval



The agent integrates Jira through LangChain tools implemented in `jira\_tools.py`:



| Tool | Purpose |

|---|---|

| `search\_issues` | Finds assessment requirements and scoped Jira records. |

| `get\_issue` | Retrieves an individual Jira issue. |

| `get\_comments` | Retrieves comments associated with an issue. |

| `get\_linked\_issues` | Retrieves linked Jira records for evidence discovery. |



These tools communicate with Jira Cloud through its REST API.



The investigator uses these tools to retrieve relevant records, comments, and linked evidence. It follows Jira relationships to discover candidate evidence rather than passing the entire dataset to the LLM.



Python orchestrates the retrieval sequence and controls which evidence is passed to each LLM stage. This keeps model context focused on the relevant requirement and its supporting Jira records.



\## Technology Stack



\- Python

\- LangGraph

\- LangChain

\- LangChain-Groq

\- Pydantic

\- Jira Cloud REST API

\- Groq API



\## Project Structure



```text

TYN/

├── tests/

│   ├── test\_assessment\_reviewer.py

│   ├── test\_evidence\_evaluator.py

│   ├── test\_evidence\_interpreter.py

│   ├── test\_schemas.py

│   ├── test\_targeted\_reviews.py

│   ├── test\_validator.py

│   └── test\_workflow.py

│

├── main.py

├── workflow.py

├── state.py

├── schemas.py

├── investigator.py

├── jira\_tools.py

├── jira\_client.py

├── evidence\_interpreter.py

├── evidence\_evaluator.py

├── assessment\_reviewer.py

├── evidence\_validator.py

│

├── import\_issues.py

├── import\_comments.py

├── import\_links.py

│

├── dataset.json

├── source\_id\_mapping.json

├── assessment\_report.json

│

├── requirements.txt

├── .env.example

├── .gitignore

└── README.md

```



\## Configuration



Create a `.env` file in the project root using `.env.example` as a template.



Required environment variables:



\- `JIRA\_BASE\_URL`

\- `JIRA\_EMAIL`

\- `JIRA\_API\_TOKEN`

\- `GROQ\_API\_KEY`



Never commit your actual `.env` file or API credentials.



\## Installation



Create a virtual environment:



```bash

python -m venv .venv

```



Activate it on Windows:



```cmd

.venv\\Scripts\\activate

```



Install dependencies:



```bash

pip install -r requirements.txt

```



\## Jira Dataset Import



The importer scripts support repeatable dataset ingestion.



Run them in this order:



```bash

python import\_issues.py

python import\_comments.py

python import\_links.py

```



The importer preserves source record identifiers, comments, and relationships through the source ID mapping.



The assessment dataset uses the scope label:



`tyn-release-assessment-v2`



Ensure the Jira project and dataset are configured correctly before running the importer.



The supplied dataset should only be included or redistributed where permitted.



\## Running the Assessment



After Jira records have been imported and environment variables are configured, run:



```bash

python main.py

```



The application investigates the mandatory release requirements and saves its progress and final assessment report as JSON files.



\## Assessment Decision Rules



Each requirement receives one of three decisions:



\- \*\*PASS:\*\* Applicable affirmative evidence satisfies the requirement.

\- \*\*FAIL:\*\* Applicable evidence demonstrates that the requirement has failed or been violated.

\- \*\*INSUFFICIENT\_EVIDENCE:\*\* Evidence is missing, inconclusive, or does not establish the required scope.



Overall release status:



\- \*\*READY:\*\* Every mandatory requirement passes.

\- \*\*NEEDS\_REVIEW:\*\* No mandatory requirement fails, but at least one has insufficient evidence.

\- \*\*BLOCKED:\*\* At least one mandatory requirement fails.



\## Assessment Scope



The assessment targets:



| Field | Target |

|---|---|

| Release | R2.4 |

| Commit | b7a91f2 |

| Service | atlas-assistant |

| Environment | production |

| Prompt version | p7 |



Jira is the sole evidence source used by the assessment agent. External URLs and unrelated records are not treated as release evidence.



\## Testing



The `tests/` directory contains tests for:



\- Assessment reviewer

\- Evidence evaluator

\- Evidence analyst

\- Pydantic schemas

\- Evidence validator

\- Complete assessment workflow



Run tests from the project root:



```bash

python -m pytest tests/

```



Some integration tests require Jira credentials and Groq API access. LLM-based tests may consume API tokens.



\## Assessment Output



The generated `assessment\_report.json` contains:



\- Requirement-level decisions.

\- Proposed assessments and review results.

\- Supporting and contradicting evidence references.

\- Evidence gaps and reasoning.

\- Investigation traces.

\- Model token usage where available.

\- Overall release status.



\## Limitations



\- Assessment quality depends on the completeness and accuracy of Jira evidence.

\- LLM outputs are subject to structured-output and validation checks.

\- Missing evidence is not automatically treated as proof of failure.

\- The system does not independently verify facts outside Jira.

\- Token usage and execution time depend on the model API and retrieval workload.



\## AI Assistance Disclosure



AI assistance was used during development for implementation guidance, code review, debugging, schema refinement, and documentation. The application integration, workflow implementation, testing, and assessment execution were carried out as part of this project.

