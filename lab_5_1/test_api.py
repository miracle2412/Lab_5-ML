
"""
Integration tests for the deployed
Customer Visit Prediction API.
"""

import os
import time
from uuid import uuid4, UUID
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests


BASE_URL = os.getenv(
    "API_URL",
    "http://localhost:8000"
).rstrip("/")


VALID_CUSTOMER = {
    "recency": 5,
    "history": 250.0,
    "mens": 1,
    "womens": 0,
    "newbie": 0,
    "zip_code": "Urban",
    "channel": "Web"
}


def submit_task(customer):

    response = requests.post(
        f"{BASE_URL}/predict",
        json=customer,
        timeout=10
    )

    assert response.status_code == 202

    return response.json()["task_id"]


def wait_for_task(task_id):

    deadline = time.monotonic() + 30

    while time.monotonic() < deadline:

        response = requests.get(
            f"{BASE_URL}/result/{task_id}",
            timeout=10
        )

        assert response.status_code == 200

        data = response.json()

        if data["status"] == "completed":
            return data

        assert data["status"] != "failed", data

        time.sleep(0.1)

    pytest.fail("Task processing timeout.")


# Test 1: Service availability

def test_root_endpoint():

    response = requests.get(
        BASE_URL,
        timeout=10
    )

    assert response.status_code == 200
    assert "service" in response.json()


# Test 2: Model availability

def test_health_endpoint():

    response = requests.get(
        f"{BASE_URL}/health",
        timeout=10
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["model_loaded"] is True


# Test 3: Asynchronous task submission

def test_prediction_submission():

    response = requests.post(
        f"{BASE_URL}/predict",
        json=VALID_CUSTOMER,
        timeout=10
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "queued"

    UUID(data["task_id"])


# Test 4: Complete prediction lifecycle

def test_prediction_result():

    task_id = submit_task(VALID_CUSTOMER)

    data = wait_for_task(task_id)

    result = data["result"]

    assert data["task_id"] == task_id
    assert data["status"] == "completed"
    assert 0 <= result["visit_probability"] <= 1
    assert result["prediction"] in [0, 1]
    assert result["inference_time_ms"] >= 0

    assert result["prediction"] == int(
        result["visit_probability"] >= result["threshold"]
    )


# Test 5: Alternative submission endpoint

def test_submit_alias():

    response = requests.post(
        f"{BASE_URL}/submit",
        json=VALID_CUSTOMER,
        timeout=10
    )

    assert response.status_code == 202

    result = wait_for_task(
        response.json()["task_id"]
    )

    assert result["status"] == "completed"


# Tests 6-9: Invalid input validation

@pytest.mark.parametrize(
    "field,value",
    [
        ("recency", -1),
        ("history", -100),
        ("mens", 7),
        ("channel", "Instagram")
    ]
)
def test_invalid_input(field, value):

    customer = VALID_CUSTOMER.copy()

    customer[field] = value

    response = requests.post(
        f"{BASE_URL}/predict",
        json=customer,
        timeout=10
    )

    assert response.status_code == 422


# Test 10: Missing required field

def test_missing_feature():

    customer = VALID_CUSTOMER.copy()

    del customer["recency"]

    response = requests.post(
        f"{BASE_URL}/predict",
        json=customer,
        timeout=10
    )

    assert response.status_code == 422


# Test 11: Unknown task

def test_unknown_task():

    response = requests.get(
        f"{BASE_URL}/result/{uuid4()}",
        timeout=10
    )

    assert response.status_code == 404


# Test 12: Invalid UUID

def test_invalid_task_id():

    response = requests.get(
        f"{BASE_URL}/result/invalid-id",
        timeout=10
    )

    assert response.status_code == 422


# Test 13: Prediction reproducibility

def test_prediction_consistency():

    first = wait_for_task(
        submit_task(VALID_CUSTOMER)
    )

    second = wait_for_task(
        submit_task(VALID_CUSTOMER)
    )

    assert first["task_id"] != second["task_id"]

    assert first["result"]["visit_probability"] == pytest.approx(
        second["result"]["visit_probability"]
    )


# Test 14: Concurrent task submission

def test_concurrent_requests():

    customers = [
        {
            **VALID_CUSTOMER,
            "history": 100.0 + i * 50
        }
        for i in range(10)
    ]

    with ThreadPoolExecutor(max_workers=5) as executor:

        task_ids = list(
            executor.map(submit_task, customers)
        )

    assert len(task_ids) == 10
    assert len(set(task_ids)) == 10

    with ThreadPoolExecutor(max_workers=5) as executor:

        results = list(
            executor.map(wait_for_task, task_ids)
        )

    assert all(
        result["status"] == "completed"
        for result in results
    )
