
FROM python:3.11-slim

LABEL description="Laboratory Work No. 5.1 - Asynchronous ML Microservice"
LABEL version="1.0.0"

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create artifact directories
RUN mkdir -p models results

# Expose REST API port
EXPOSE 8000

# Start the application
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
