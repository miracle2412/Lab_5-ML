
# Laboratory Work No. 5 — ML Deployment & Agentic AI

**Customer response prediction · Model Context Protocol · Local language models**

This repository demonstrates two complementary approaches to deploying machine learning and AI systems. Part 5.1 exposes a trained classifier through an asynchronous REST API. Part 5.2 implements a database-backed marketing assistant using a custom MCP server, a custom MCP client, and a locally hosted language model.

Both applications use the Hillstrom Email Marketing dataset. They share the dataset, but run independently: the assistant does not call the prediction API.

## Project overview

| Component | Lab 5.1 — Customer Visit Prediction API | Lab 5.2 — Marketing Intelligence |
|---|---|---|
| Objective | Deploy a trained ML model | Build an agentic database assistant |
| Core technologies | FastAPI, scikit-learn, asyncio | PostgreSQL, MCP, Ollama, Streamlit |
| Model | Logistic Regression | Qwen 2.5 3B |
| Interface | HTTP API, Swagger, Python client | Interactive dashboard and chat |
| Local port | 8000 | 8501 |
| Documentation | [Lab 5.1 README](lab_5_1/README.md) | [Lab 5.2 README](lab_5_2/README.md) |

## Architecture

```mermaid
flowchart LR
    D[Hillstrom CSV] --> T[Training pipeline]
    T --> M[Serialized classifier]
    C[HTTP client] --> A[FastAPI and async worker]
    M --> A
    D --> S[Database seeding]
    S --> P[(PostgreSQL)]
    U[Browser] --> W[Streamlit]
    W --> G[AI agent]
    G <-->|HTTP| O[Ollama / Qwen]
    G --> K[MCP client]
    W --> K
    K <-->|stdio| R[MCP server]
    R --> P
```

## Reference results

| Metric | Recorded result |
|---|---:|
| Dataset size | 64,000 |
| Classifier ROC-AUC | 0.6350 |
| Highest observed API throughput | 124.70 tasks/s |
| API benchmark success rate | 100% (400 tasks) |
| API automated tests | 14/14 passed |
| MCP integration tests | 17/17 passed |
| Agent safety tests | 5/5 passed |
| LLM diagnostics | 4/4 checks passed |
| Agent demonstration | 3/3 correct tool selections |

These are saved reference experiments, not guarantees of accuracy or production performance. The classifier produces no positive predictions at its default threshold, and the LLM can misinterpret database results.

![API performance benchmark](lab_5_1/figures/performance_dashboard.png)

## Getting started

Use GitHub Codespaces or a local environment with Docker and Docker Compose. A Bash-compatible terminal is assumed. The reference implementation ran on a cloud machine with two CPU cores and approximately 8 GiB of RAM; no GPU or paid LLM API was required.

1. Open or clone this repository and enter its root directory.
2. Follow the [Lab 5.1 setup guide](lab_5_1/README.md#6-getting-started) to train or launch the prediction API.
3. Follow the [Lab 5.2 setup guide](lab_5_2/README.md#quick-start) to configure PostgreSQL, seed the database, download Qwen and launch the dashboard.
4. In Codespaces, forward the required ports and keep their visibility private.

The full setup instructions include commands for testing, stopping services and reproducing experiments. The two parts need not run simultaneously.

## Repository layout

```text
ml-lab-5/
├── README.md
├── lab_5_1/
│   ├── README.md
│   ├── data/             # Shared dataset
│   ├── models/           # Trained pipeline
│   ├── figures/          # Benchmark visualization
│   ├── results/          # ML metrics and API experiments
│   └── Python modules and Dockerfile
└── lab_5_2/
    ├── README.md
    ├── .env.example
    ├── .streamlit/
    ├── docker-compose.yml
    ├── results/          # MCP, LLM and integration reports
    └── Python modules and Dockerfile
```

## Scope and limitations

- Educational implementation; no production authentication or authorization.
- The prediction API uses in-memory task storage and a single worker.
- The assistant uses observed campaign statistics, not individual causal uplift estimates.
- Claude Desktop integration and an additional LLM-provider experiment were not performed. MCP interoperability was demonstrated using the custom stdio client; Claude Desktop compatibility remains unverified.
- Experimental results depend on hardware, software versions and model behavior.

## Reproducibility

Dependency versions, model artifacts and reference results are included. Run the documented tests and benchmarks in your own environment and report independently obtained results. Do not commit `.env` files, credentials or private access tokens. Attribute the original implementation and any subsequent contributions appropriately.
