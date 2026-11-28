
"""
Asynchronous background prediction worker.

The worker processes queued tasks independently
of incoming HTTP requests.
"""

import asyncio
import logging
import time

from pathlib import Path
from uuid import uuid4

import joblib
import pandas as pd


logger = logging.getLogger(__name__)

MODEL_PATH = (
    Path(__file__).resolve().parent
    / "models"
    / "model.joblib"
)


class PredictionWorker:

    def __init__(self, max_queue_size=100):

        self.model = None

        self.queue = asyncio.Queue(
            maxsize=max_queue_size
        )

        self.tasks = {}

        self.worker_task = None

    # ==========================================
    # Model loading
    # ==========================================

    def load_model(self):

        if not MODEL_PATH.exists():

            raise FileNotFoundError(
                f"Model not found: {MODEL_PATH}"
            )

        self.model = joblib.load(MODEL_PATH)

        logger.info("ML model successfully loaded.")

    # ==========================================
    # Task submission
    # ==========================================

    def submit(self, features):

        task_id = str(uuid4())

        self.queue.put_nowait(
            (task_id, features)
        )

        self.tasks[task_id] = {
            "task_id": task_id,
            "status": "queued",
            "result": None,
            "error": None
        }

        return task_id

    # ==========================================
    # Task retrieval
    # ==========================================

    def get_task(self, task_id):

        return self.tasks.get(str(task_id))

    # ==========================================
    # ML inference
    # ==========================================

    def predict(self, features):

        start_time = time.perf_counter()

        customer = pd.DataFrame([features])

        probability = float(
            self.model.predict_proba(customer)[0, 1]
        )

        threshold = 0.5

        prediction = int(
            probability >= threshold
        )

        elapsed_ms = (
            time.perf_counter() - start_time
        ) * 1000

        return {
            "visit_probability": probability,
            "prediction": prediction,
            "threshold": threshold,
            "model_version": "1.0.0",
            "inference_time_ms": elapsed_ms
        }

    # ==========================================
    # Background processing loop
    # ==========================================

    async def process_tasks(self):

        logger.info("Background worker started.")

        while True:

            task_id, features = await self.queue.get()

            try:

                self.tasks[task_id]["status"] = (
                    "processing"
                )

                # Run synchronous ML inference
                # outside the main event loop.
                result = await asyncio.to_thread(
                    self.predict,
                    features
                )

                self.tasks[task_id]["result"] = result

                self.tasks[task_id]["status"] = (
                    "completed"
                )

                logger.info(
                    "Task %s completed.",
                    task_id
                )

            except Exception:

                self.tasks[task_id]["status"] = "failed"

                self.tasks[task_id]["error"] = (
                    "Prediction processing failed."
                )

                logger.exception(
                    "Task %s failed.",
                    task_id
                )

            finally:

                self.queue.task_done()

    # ==========================================
    # Worker lifecycle
    # ==========================================

    async def start(self):

        await asyncio.to_thread(self.load_model)

        self.worker_task = asyncio.create_task(
            self.process_tasks()
        )

    async def stop(self):

        if self.worker_task is not None:

            self.worker_task.cancel()

            try:

                await self.worker_task

            except asyncio.CancelledError:

                pass

        logger.info("Background worker stopped.")
