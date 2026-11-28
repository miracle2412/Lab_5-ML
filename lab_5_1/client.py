
"""
Laboratory Work No. 5.1

HTTP client for the asynchronous
Customer Visit Prediction API.
"""

import os
import time
import json

import requests


BASE_URL = os.getenv(
    "API_URL",
    "http://localhost:8000"
).rstrip("/")

POLL_INTERVAL = 0.25
MAX_WAIT_TIME = 30


class PredictionClient:

    def __init__(self, base_url=BASE_URL):

        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def check_health(self):

        response = self.session.get(
            f"{self.base_url}/health",
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    def submit_prediction(self, features):

        response = self.session.post(
            f"{self.base_url}/predict",
            json=features,
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    def get_result(self, task_id):

        response = self.session.get(
            f"{self.base_url}/result/{task_id}",
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    def wait_for_result(self, task_id):

        deadline = (
            time.monotonic() + MAX_WAIT_TIME
        )

        previous_status = None

        while time.monotonic() < deadline:

            result = self.get_result(task_id)

            status = result["status"]

            if status != previous_status:

                print(f"Task status: {status}")

                previous_status = status

            if status == "completed":
                return result

            if status == "failed":

                raise RuntimeError(
                    result.get("error")
                    or "Prediction failed."
                )

            time.sleep(POLL_INTERVAL)

        raise TimeoutError(
            "Prediction exceeded the waiting time."
        )

    def close(self):

        self.session.close()


def main():

    customer = {
        "recency": 5,
        "history": 250.0,
        "mens": 1,
        "womens": 0,
        "newbie": 0,
        "zip_code": "Urban",
        "channel": "Web"
    }

    client = PredictionClient()

    print("=" * 65)
    print("CUSTOMER VISIT PREDICTION CLIENT")
    print("=" * 65)

    try:

        print("\nSERVICE HEALTH")

        health = client.check_health()

        print(json.dumps(health, indent=4))

        print("\nCUSTOMER FEATURES")

        print(json.dumps(customer, indent=4))

        start = time.perf_counter()

        task = client.submit_prediction(customer)

        task_id = task["task_id"]

        print("\nTASK SUBMITTED")

        print(f"Task ID: {task_id}")
        print(f"Initial status: {task['status']}")

        response = client.wait_for_result(task_id)

        elapsed = time.perf_counter() - start

        result = response["result"]

        print("\nPREDICTION RESULT")
        print("-" * 65)

        print(
            f"Visit probability: "
            f"{result['visit_probability']:.2%}"
        )

        print(
            f"Binary prediction: "
            f"{result['prediction']}"
        )

        print(
            f"Model version: "
            f"{result['model_version']}"
        )

        print(
            f"Inference time: "
            f"{result['inference_time_ms']:.3f} ms"
        )

        print(
            f"End-to-end latency: "
            f"{elapsed * 1000:.3f} ms"
        )

        print("=" * 65)
        print("PREDICTION COMPLETED SUCCESSFULLY")
        print("=" * 65)

    finally:

        client.close()


if __name__ == "__main__":
    main()
