
# Marketing Intelligence

### Laboratory Work No. 5.2 — MCP Server and Agentic Client

[Back to repository overview](../README.md)

A containerized marketing analytics workspace combining a PostgreSQL database, a custom Model Context Protocol (MCP) server, a Python MCP client, a local Qwen language model and an interactive Streamlit interface. The application answers natural-language questions about customer records and marketing campaigns, exposes exact tool results, and requests explicit confirmation before database modifications through the agent.

## 1. Technology stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, SQLAlchemy, HTTPX |
| Database | PostgreSQL 16 Alpine |
| Tool protocol | MCP over stdio |
| LLM runtime | Ollama 0.40.18 |
| Language model | Qwen 2.5 3B (`qwen2.5:3b`) |
| Web interface | Streamlit, Pandas, Plotly |
| Deployment | Docker Compose, GitHub Codespaces |
| Testing | Pytest, SQL verification, manual UI checks |

## 2. System architecture

```mermaid
flowchart TD
    U[User browser] --> UI[Streamlit application]
    subgraph Compose[Docker Compose]
        subgraph B[Backend container]
            UI --> A[MarketingAgent]
            UI --> C[MCP client]
            A --> C
            C <-->|stdio| S[MCP server subprocess]
        end
        A <-->|HTTP /api/chat| L[Ollama / Qwen 2.5 3B]
        S -->|SQLAlchemy| P[(PostgreSQL)]
        V[(postgres_data)] --- P
        W[(ollama_data)] --- L
    end
```

The MCP client discovers tools and their input schemas dynamically. The agent converts these schemas to Ollama's function format, submits the question, validates the requested tool name and arguments, executes read operations via MCP, and returns tool results to the model for a natural-language explanation. The agent limits the interaction to five iterations. Write requests are returned to the interface as pending actions rather than executed automatically.

The dashboard retrieves statistics directly through MCP; its numerical displays do not depend on the language model's arithmetic.

## 3. Dataset and relational schema

The shared CSV is located at `../lab_5_1/data/hillstrom_email_marketing.csv`. The initial import contains 64,000 customers, three campaigns, and 64,000 campaign outcome records.

```mermaid
erDiagram
    CUSTOMERS ||--o{ CAMPAIGN_RESULTS : participates
    CAMPAIGNS ||--o{ CAMPAIGN_RESULTS : records
    CUSTOMERS {
        int customer_id PK
        int recency
        numeric history
        boolean mens
        boolean womens
        string zip_code
        boolean newbie
        string channel
    }
    CAMPAIGNS {
        int campaign_id PK
        string name
        string description
        boolean is_control
    }
    CAMPAIGN_RESULTS {
        int result_id PK
        int customer_id FK
        int campaign_id FK
        boolean visited
        boolean converted
        numeric revenue
    }
```

| Feature | Meaning |
|---|---|
| `recency` | Months since last purchase |
| `history` | Historical spending in USD |
| `mens`, `womens` | Previous purchase of men's or women's merchandise, not customer gender |
| `zip_code` | Geographic segment |
| `newbie` | New customer indicator |
| `channel` | Historical purchasing channel |
| `visit`, `conversion`, `spend` | Observed campaign outcomes |

Visit and conversion rates use all campaign customers as the denominator. Visit lift is the difference from the control visit rate in percentage points. The application does not estimate individual causal treatment effects.

## 4. Quick start

Run commands from the **repository root** using Bash (for example, the Codespaces terminal).

### 4.1. Prerequisites

Docker, Docker Compose, internet access for image/model downloads, and sufficient disk space and RAM. The reference machine had two CPU cores and approximately 8 GiB RAM. The model download was approximately 1.9 GB. No external LLM API key is needed.

```bash
docker --version
docker compose version
docker info
```

### 4.2. Configure the environment

```bash
cp -n lab_5_2/.env.example lab_5_2/.env
```

Open `lab_5_2/.env` and replace `replace_with_local_password` with a strong local password. Do not change credentials on an already initialized PostgreSQL volume without migrating them. Never commit this file.

Use the explicit `--env-file` option below so Compose resolves the settings consistently even when launched from the root directory.

### 4.3. Build and start services

```bash
docker compose --env-file lab_5_2/.env -f lab_5_2/docker-compose.yml config --quiet
docker compose --env-file lab_5_2/.env -f lab_5_2/docker-compose.yml up -d --build
docker compose --env-file lab_5_2/.env -f lab_5_2/docker-compose.yml ps
```

For subsequent commands, define a Bash helper in the same terminal:

```bash
lab2() { docker compose --env-file lab_5_2/.env -f lab_5_2/docker-compose.yml "$@"; }
```

### 4.4. Initialize the database and install the model

```bash
lab2 exec -T backend python -u seed_database.py
lab2 exec -T ollama ollama pull qwen2.5:3b
lab2 exec -T ollama ollama list
```

The seeding script creates the schema and imports the CSV. It skips an apparently complete import and refuses to seed a partially populated database to prevent duplicates. Do not open the dashboard until initial seeding has completed.

### 4.5. Open the application

```bash
curl http://localhost:8501/_stcore/health
```

Expected health response: `ok`. Open `http://localhost:8501` locally, or forward port 8501 through the Codespaces Ports panel and open the forwarded address. Keep visibility **Private**. Navigate to System Health to verify database access, discovery of eight MCP tools and availability of the model.

If data was cached before seeding, select **Refresh Dashboard Data**.

## 5. MCP tool reference

| Tool | Purpose | Access |
|---|---|---|
| `search_customers` | Filter customers by spending, channel, region and status | Read |
| `get_customer_details` | Retrieve a customer and campaign history | Read |
| `list_campaigns` | List campaigns | Read |
| `get_campaign_statistics` | Retrieve aggregate campaign outcomes | Read |
| `compare_campaigns` | Rank campaigns and compare with the control | Read |
| `get_top_segments` | Compare observed response rates by segment | Read |
| `add_customer` | Insert a customer record | Write |
| `create_campaign` | Insert a campaign record | Write |

Example tool arguments:

```json
{"min_history": 500, "channel": "Web", "limit": 3}
```

Use these arguments with `search_customers`. For campaign statistics, use `{"campaign_id": 2}`. Search limits are validated by the server; the agent additionally caps customer search requests at ten records.

## 6. Web application

| Page | Functionality |
|---|---|
| Overview | Customer count, visit/conversion KPIs, revenue charts and campaign summary |
| Campaigns | Metric selection, individual campaign details and audience segmentation |
| Customers | Filtered customer search, details and CSV export |
| AI Assistant | Natural-language questions, MCP execution traces, confirmation/cancellation controls |
| System Health | Database and MCP checks, installed model and runtime information |

Example questions:

- Which email campaign achieved the highest website visit rate?
- Find three customers with at least $500 in historical spending using the Web channel.
- Get the statistics for campaign ID 2.
- Compare customer response rates across purchasing channels.

Expand the MCP execution trace to inspect actual arguments, tool status and raw results. Chat history is displayed within the session, but requests are processed independently rather than with multi-turn model memory.

## 7. Reference campaign results

| Campaign | Customers | Visits | Purchases | Visit rate | Conversion | Revenue | Visit lift |
|---|---:|---:|---:|---:|---:|---:|---:|
| No E-Mail | 21,306 | 2,262 | 122 | 10.62% | 0.57% | $13,908.33 | 0.00 pp |
| Mens E-Mail | 21,307 | 3,894 | 267 | 18.28% | 1.25% | $30,311.69 | 7.66 pp |
| Womens E-Mail | 21,387 | 3,238 | 189 | 15.14% | 0.88% | $23,038.11 | 4.52 pp |

The highest observed website visit rate belongs to Mens E-Mail. These aggregate results describe the recorded experiment, not personalized causal effects.

## 8. Testing and experimental results

### 8.1. MCP and agent regression tests

```bash
lab2 exec -T backend pytest -v test_mcp.py test_agent.py --junitxml=results/final_test_report.xml
```

| Suite | Passed | Failed |
|---|---:|---:|
| MCP integration | 17 | 0 |
| Agent safety | 5 | 0 |
| Final combined run | 22 | 0 |

The saved final report records 13.117 seconds. The agent safety tests use mocked LLM outputs to exercise deterministic confirmation and validation logic, rather than claiming statistical reliability of the language model.

### 8.2. MCP protocol demonstration

```bash
lab2 exec -T backend python -u mcp_client.py
```

### 8.3. LLM diagnostics

```bash
lab2 exec -T backend python -u test_llm.py
lab2 exec -T ollama ollama ps
docker stats --no-stream
```

| Diagnostic | Recorded result |
|---|---|
| API availability | PASS |
| Model availability | PASS |
| Nonempty text generation | PASS |
| Native tool calling | PASS |
| Text response time | 7.33 s |
| Generation speed | 5.62 tokens/s |
| Tool selection time | 11.66 s |

The text-generation check tests availability, not semantic correctness. In the saved response, the model describes conversion using visitors as the denominator; the application instead uses all campaign customers.

### 8.4. End-to-end agent demonstration

```bash
lab2 exec -T backend python -u agent.py
```

| Task | Selected tool | Status | Time |
|---|---|---|---:|
| Best email campaign | `compare_campaigns` | Completed | 137.46 s |
| Filtered customer search | `search_customers` | Completed | 62.71 s |
| Campaign ID 2 statistics | `get_campaign_statistics` | Completed | 38.76 s |

All three saved requests selected appropriate tools and executed successfully. Mean end-to-end time was approximately 79.64 seconds. This is a small demonstration, not a general accuracy benchmark.

Domain-specific prompting corrected the earlier interpretation of merchandise flags as gender. Remaining observed issues include reversal of a comparison direction, omission of one merchandise flag for customer 61448, and a normalized spelling of the source geographic label `Surburban` in generated text. Exact tool results should be preferred over generated explanations. The final prompt includes further numerical and terminology rules; the saved demonstration does not independently validate those later edits.

### 8.5. Database write verification

The saved SQL report confirms insertion of campaign ID 4 (`MCP Safety Test`) and customer ID 64001 with historical spending of $123.45 and the specified attributes. During the test the database contained 64,001 customers, four campaigns and 64,000 campaign results. The original number of campaign outcomes remained unchanged.

To reproduce manually, use a disposable test database or a dedicated test instance. Ask the agent to create a uniquely named test campaign, inspect pending arguments, cancel once, and verify that no record was created. Repeat and confirm, then verify the returned ID against PostgreSQL. Test customer creation similarly. Remove only the identified test records after verifying that they have no campaign outcomes. Do not reuse reference IDs as deletion targets in another database.

The stored write report documents the insertions, not the subsequent cleanup or a separate manual cancellation trace. Automated cancellation is covered by the agent tests.

## 9. Repository structure and evidence

| File | Responsibility |
|---|---|
| `database.py`, `models.py` | Database connection and relational schema |
| `seed_database.py` | Initial dataset import |
| `mcp_server.py`, `mcp_client.py` | Tool definitions and stdio protocol transport |
| `agent.py` | LLM orchestration and write confirmation |
| `streamlit_app.py` | Five-page web application |
| `.streamlit/config.toml` | UI theme and server configuration |
| `docker-compose.yml`, `Dockerfile` | Service deployment |
| `requirements.txt`, `.env.example` | Dependencies and configuration template |

Reference artifacts:

- [MCP demonstration](results/mcp_demo_results.json)
- [MCP test report](results/mcp_test_report.xml)
- [LLM diagnostics](results/llm_diagnostics.json)
- [Agent demonstration](results/agent_demo_results.json)
- [Agent safety tests](results/agent_test_report.xml)
- [Final regression report](results/final_test_report.xml)
- [Database write verification](results/write_operations_report.txt)
- [Python environment snapshot](results/environment.txt)

## 10. Troubleshooting

| Symptom | Action |
|---|---|
| Missing DB environment variable | Check `.env`, Compose settings and the explicit forwarding of DB variables in `mcp_client.py`. |
| Database not initialized | Run `seed_database.py` and refresh the dashboard. |
| Model not installed | Run `lab2 exec -T ollama ollama pull qwen2.5:3b`. |
| No model loaded | Normal standby after five minutes of inactivity; a request loads the model. |
| Slow generation | Check `docker stats --no-stream` and `lab2 logs --tail=50 ollama`; CPU-only inference can take substantial time. |
| UI not reachable | Check `lab2 ps`, backend logs, health endpoint and port forwarding. |
| Pydantic `IncompleteFieldDefinitionWarning` | Recorded during working MCP runs; investigate dependency compatibility if functionality fails. |
| Dependencies changed | Run `lab2 up -d --build`. |

## 11. Stopping and restarting

```bash
lab2 down
lab2 up -d
```

Named volumes preserve the database and downloaded model. Do not use `down -v` unless intentionally destroying both volumes and their contents. A normal restart does not require downloading the model again.

## 12. Limitations and assignment scope

- Claude Desktop integration was not performed in the cloud-based environment. The custom MCP client demonstrates protocol functionality; compatibility with Claude Desktop remains unverified.
- The additional LLM-provider experiment requested in the course materials was not performed. Only the local Ollama configuration was evaluated.
- Small-model generation can be slow and can introduce semantic or numerical errors despite correct tool execution.
- Source geographic labels and accepted filter values may differ in spelling; data normalization should be improved.
- Confirmation is enforced by the application agent, not by a complete database authorization system. A directly connected MCP client can invoke write tools. Keep the deployment private.
- No production authentication, streaming chat output or persistent conversation storage is implemented.
- Saved test artifacts describe the reference environment; rerun them independently after changes.

## 13. Conclusion

The project demonstrates a working MCP server and client, database-backed analytics, local LLM tool selection and a user-facing agentic interface. It separates exact database computation from probabilistic language generation and documents the resulting trade-offs in reliability, performance and deployment complexity.
