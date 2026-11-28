
# Customer Visit Prediction API

[Back to repository overview](../README.md)

### Laboratory Work No. 5.1
Machine Learning Model Deployment and Asynchronous Processing

## 1. Project Overview

Customer Visit Prediction API is a containerized machine
learning microservice designed to estimate the probability
of a customer visiting a website based on historical
purchasing behavior.

The project demonstrates the transition from machine
learning experimentation to practical model deployment
using a REST API, asynchronous task processing,
Docker containerization, and automated testing.

## 2. Key Features

- Reproducible machine learning training pipeline.
- Automated numerical and categorical preprocessing.
- Model serialization using Joblib.
- REST API implemented with FastAPI.
- Asynchronous background prediction worker.
- Unique task identification using UUID.
- HTTP polling for prediction retrieval.
- Automatic request validation.
- Interactive Swagger API documentation.
- Docker-based deployment.
- Automated integration testing.
- Concurrent request performance benchmarking.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Programming language |
| Scikit-learn | Machine learning |
| Pandas | Data processing |
| NumPy | Numerical computations |
| FastAPI | REST API |
| Pydantic | Input validation |
| Asyncio | Asynchronous processing |
| Uvicorn | ASGI web server |
| Joblib | Model serialization |
| Docker | Containerization |
| Pytest | Integration testing |
| Matplotlib | Performance visualization |

## 4. System Architecture

```mermaid
flowchart TD
    A[HTTP Client] -->|POST /predict| B[FastAPI Server]
    B --> C[Input Validation]
    C --> D[Async Task Queue]
    B -->|202 Accepted + UUID| A
    D --> E[Background Worker]
    E --> F[ML Prediction Pipeline]
    F --> G[Task Result Storage]
    A -->|GET /result/task_id| B
    B --> G
    G --> B
    B -->|Prediction Result| A
```

The server accepts prediction requests without waiting
for machine learning inference to finish.

Each request receives a unique task identifier.
A background worker processes the task, while the client
periodically retrieves its status through HTTP polling.

## 5. Project Structure

```text
lab_5_1/
├── data/
│   └── hillstrom_email_marketing.csv
├── models/
│   └── model.joblib
├── results/
│   ├── metrics.json
│   ├── api_test_report.xml
│   ├── benchmark_summary.csv
│   ├── benchmark_requests.csv
│   └── benchmark_summary.json
├── figures/
│   └── performance_dashboard.png
├── train_model.py
├── schemas.py
├── worker.py
├── app.py
├── client.py
├── test_api.py
├── benchmark.py
├── visualize_benchmark.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
└── README.md
```

## 6. Getting Started

### 6.1. Recommended Environment

GitHub Codespaces is recommended because it provides
a cloud-based development environment with terminal
access and Docker support when properly configured.

No local Python or Docker installation is required
when using Codespaces.

To open the project:

1. Open the repository on GitHub.
2. Click Code.
3. Select the Codespaces tab.
4. Create a new codespace.
5. Open the integrated terminal.

All commands below must be executed from the root
directory of the repository.

### 6.2. Environment Verification

```bash
python --version
docker --version
docker compose version
docker info
```

Verify Docker functionality (optional):

```bash
docker run --rm hello-world
```

### 6.3. Dataset Preparation

The project uses the Hillstrom Email Marketing dataset
containing 64,000 customer observations.

Ensure that the dataset is available at:

```text
lab_5_1/data/hillstrom_email_marketing.csv
```

The CSV is included in this repository. If it is missing, restore it
from the repository or obtain the original Hillstrom dataset.

### 6.4. Build the Docker Image

```bash
docker build -t customer-ml-api:1.1 ./lab_5_1
```

### 6.5. Train the Machine Learning Model

A trained pipeline is already included. To reproduce the training
experiment, run the following commands; otherwise skip to startup.

```bash
mkdir -p lab_5_1/models lab_5_1/results

docker run --rm \
  -v "$(pwd)/lab_5_1/models:/app/models" \
  -v "$(pwd)/lab_5_1/results:/app/results" \
  customer-ml-api:1.1 \
  python train_model.py
```

Verify the generated artifacts:

```bash
ls -lh lab_5_1/models/
cat lab_5_1/results/metrics.json
```

The serialized model includes both data preprocessing
and the trained Logistic Regression classifier.

### 6.6. Start the REST API

Rebuild the image to include the trained model:

```bash
docker build -t customer-ml-api:1.1 ./lab_5_1
```

Start the container:

```bash
docker run -d \
  --name customer-ml-api \
  -p 127.0.0.1:8000:8000 \
  customer-ml-api:1.1
```

Check the container status:

```bash
docker ps
docker logs customer-ml-api
```

Verify the API:

```bash
curl http://localhost:8000/health
```

Expected response structure:

```json
{
  "status": "healthy",
  "model_loaded": true,
  "queue_size": 0,
  "service_version": "1.0.0"
}
```

### 6.7. Open Swagger Documentation

In GitHub Codespaces, open the Ports panel and
forward port 8000 if necessary.

Open the forwarded address in the browser and
append `/docs` to the URL.

Keep the forwarded port private.

## 7. API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Service information |
| GET | /health | Service health status |
| POST | /predict | Submit prediction task |
| POST | /submit | Alternative submission endpoint |
| GET | /result/{task_id} | Retrieve task result |
| GET | /docs | Swagger documentation |
| GET | /redoc | ReDoc documentation |

### Example Prediction Request

```json
{
  "recency": 5,
  "history": 250.0,
  "mens": 1,
  "womens": 0,
  "newbie": 0,
  "zip_code": "Urban",
  "channel": "Web"
}
```

The submission endpoint returns HTTP 202 Accepted
and a unique task identifier.

The possible task states are:

- queued
- processing
- completed
- failed

The prediction result contains the estimated
website visit probability, binary prediction,
classification threshold, model version,
and inference execution time.

## 8. Python HTTP Client

Run the standalone HTTP polling client:

```bash
docker run --rm \
  --network container:customer-ml-api \
  customer-ml-api:1.1 \
  python client.py
```

The client automatically submits a prediction task,
retrieves its status, and displays the final result.

## 9. Machine Learning Evaluation

The model was trained using an 80/20 stratified
training and test split.

### Reference Experiment

| Metric | Value |
|---|---:|
| Dataset size | 64,000 |
| Training records | 51,200 |
| Test records | 12,800 |
| Training time | 0.156 s |
| Accuracy | 85.32% |
| ROC-AUC | 0.6350 |
| Average Precision | 0.2173 |
| Brier Score | 0.1219 |
| Precision | 0.0000 |
| Recall | 0.0000 |
| F1-score | 0.0000 |

The default classification threshold of 0.5 produces
no positive predictions in the reference experiment.

Therefore, accuracy should not be interpreted as
evidence of strong classification performance.

The primary service output is the estimated response
probability rather than the binary classification. ROC-AUC indicates
modest ranking performance; threshold selection and calibration should
be evaluated separately before operational use. The target is website
visitation, not purchase conversion or causal treatment effect.

## 10. Automated Integration Testing

Execute the test suite:

```bash
docker run --rm \
  --network container:customer-ml-api \
  -v "$(pwd)/lab_5_1/results:/app/results" \
  customer-ml-api:1.1 \
  pytest -v test_api.py \
  --junitxml=results/api_test_report.xml
```

The test suite covers:

- Service availability.
- Model initialization.
- Task submission.
- Prediction retrieval.
- Input validation.
- Invalid task identifiers.
- Missing input features.
- Prediction reproducibility.
- Concurrent request submission.

Reference test result:

```text
14 passed in 0.40s
```

## 11. Performance Benchmark

The benchmark evaluates 100 prediction tasks for
each concurrency level.

```bash
docker run --rm \
  --network container:customer-ml-api \
  -v "$(pwd)/lab_5_1/results:/app/results" \
  customer-ml-api:1.1 \
  python benchmark.py
```

### Reference Benchmark Results

| Clients | Tasks/s | Mean Latency | P95 Latency | Success |
|---:|---:|---:|---:|---:|
| 1 | 28.90 | 34.47 ms | 64.84 ms | 100% |
| 5 | 84.25 | 58.28 ms | 100.38 ms | 100% |
| 10 | 124.70 | 74.23 ms | 97.12 ms | 100% |
| 20 | 113.84 | 156.78 ms | 206.74 ms | 100% |

All 400 measured prediction tasks were completed
successfully.

The highest observed throughput was achieved
with ten concurrent clients.

At twenty concurrent clients, end-to-end latency
increased and overall throughput decreased.

Mean model inference time remained approximately
between 4.9 and 6.5 milliseconds.

These results describe the reference cloud
environment and may vary between executions.

## 12. Performance Visualization

Generate the benchmark dashboard:

```bash
mkdir -p lab_5_1/figures

docker run --rm \
  -v "$(pwd)/lab_5_1/results:/app/results:ro" \
  -v "$(pwd)/lab_5_1/figures:/app/figures" \
  customer-ml-api:1.1 \
  python visualize_benchmark.py
```

![Performance Dashboard](figures/performance_dashboard.png)

## 13. Troubleshooting

### Container name already exists

```bash
docker rm -f customer-ml-api
```

Then repeat the container startup command.

### Model file not found

Verify the dataset location, repeat model training,
and rebuild the Docker image.

### API documentation is unavailable

Check container logs and verify that port 8000
is forwarded in GitHub Codespaces.

### Updated source files are not reflected

Rebuild the Docker image and recreate the container.

## 14. Current Limitations

- Task results are stored in memory.
- Task history is lost after service restart.
- A single background worker processes predictions.
- Authentication is not implemented.
- Automatic task expiration is not implemented.
- The service is intended for educational use.
- Benchmark results depend on the execution environment.

## 15. Future Improvements

- Redis-based task storage.
- Multiple background workers.
- Persistent prediction history.
- Authentication and authorization.
- Model version management.
- Monitoring and observability.
- Classification threshold optimization.

## 16. Stopping the Service

```bash
docker stop customer-ml-api
docker rm customer-ml-api
```

## 17. Conclusion

This project demonstrates the complete lifecycle
of a machine learning microservice, from model
training and serialization to asynchronous
deployment, API integration testing, and
performance evaluation.

The experimental results demonstrate successful
processing of concurrent prediction requests
within the tested environment.

## 18. Reproducibility and Contributions

Reference experimental results are included
for comparison.

Users reproducing the project should execute the
training, testing, and benchmarking procedures
in their own development environment and document
their independently obtained results.

Original implementation and subsequent
contributions should be attributed appropriately.

---

Laboratory Work No. 5.1
Machine Learning Deployment
