FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-dan \
    tesseract-ocr-eng \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Pre-download the HuggingFace model (optional, speeds up first run)
RUN python -c "from transformers import pipeline; pipeline('image-classification', model='acd20000/FloorplanValidator')"

CMD ["python", "-m", "scripts.run_crawler"]
