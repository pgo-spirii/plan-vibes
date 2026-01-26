# Danish Property Floor Plan Crawler

A Python-based crawler for Danish property portals that fetches images, classifies them as floor plans using ML (completely free - no API costs), and stores results in a database.

## Features

- **Multi-portal support**: Boligsiden, BoligPortal, Nybolig, Boliga, Danbolig
- **Free ML pipeline**: FloorplanValidator (HuggingFace) + Tesseract OCR
- **No training required**: Uses pre-trained models out of the box
- **Local development**: Docker Compose with MinIO + PostgreSQL
- **Production ready**: GCP Cloud Storage + Firestore support
- **Cost effective**: ~$17-20/month for 50-100k images

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Crawlers      │────▶│   Classifier    │────▶│   Storage       │
│                 │     │                 │     │                 │
│ - Boligsiden    │     │ - FloorplanVal. │     │ - MinIO (local) │
│ - BoligPortal   │     │ - Tesseract OCR │     │ - GCS (prod)    │
│ - Nybolig       │     │                 │     │                 │
│ - Boliga        │     │                 │     │ - PostgreSQL    │
└─────────────────┘     └─────────────────┘     │ - Firestore     │
                                                └─────────────────┘
```

## Quick Start

### Local Development

```bash
# Start all services (PostgreSQL, MinIO, app)
docker-compose up -d

# View logs
docker-compose logs -f app

# Run crawler for specific portal
docker-compose exec app python -m scripts.run_crawler --portal boligsiden --limit 10

# Access MinIO console (view stored images)
open http://localhost:9001  # Login: minioadmin/minioadmin

# Access pgAdmin (optional, for database management)
docker-compose --profile tools up -d pgadmin
open http://localhost:8080  # Login: admin@local.dev/admin

# Stop everything
docker-compose down

# Clean up all data
docker-compose down -v
```

### Without Docker

```bash
# Install system dependencies
# macOS:
brew install tesseract tesseract-lang

# Ubuntu/Debian:
sudo apt-get install tesseract-ocr tesseract-ocr-dan

# Install Python dependencies
pip install -r requirements.txt

# Set environment variables
export ENV=development
export DATABASE_URL=postgresql://user:pass@localhost:5432/bolig_crawler
export MINIO_ENDPOINT=localhost:9000
export MINIO_ACCESS_KEY=minioadmin
export MINIO_SECRET_KEY=minioadmin

# Run crawler
python -m scripts.run_crawler --portal boligsiden --limit 10
```

## Floor Plan Classification

The classifier uses a two-stage approach:

### Stage 1: FloorplanValidator (Always runs - FREE)

Pre-trained ResNet-50 model from HuggingFace that classifies images as "floorplan" vs "non-floorplan".

- Model: `acd20000/FloorplanValidator`
- Speed: ~50ms per image on CPU
- Cost: **Free**

### Stage 2: Tesseract OCR (Fallback for uncertain cases - FREE)

When FloorplanValidator confidence is between 0.3-0.7, we use OCR to detect Danish room labels as additional signal.

**Danish terms detected:**
- Room names: stue, værelse, soveværelse, køkken, bad, toilet, entre, etc.
- Dimensions: m², kvm, "3,5 x 4,2"
- Architectural: etage, plan, plantegning

## Project Structure

```
├── config/
│   └── settings.py          # Environment-based configuration
├── crawlers/
│   ├── base.py              # Base spider class
│   ├── boligsiden.py        # Boligsiden.dk spider
│   └── ...                  # Other portal spiders
├── classifier/
│   ├── floorplan_validator.py  # HuggingFace model wrapper
│   ├── ocr_detector.py         # Tesseract OCR + Danish terms
│   └── hybrid.py               # Combined classifier
├── storage/
│   ├── local.py             # MinIO (local dev)
│   └── gcs.py               # GCS (production)
├── database/
│   ├── postgres.py          # PostgreSQL (local dev)
│   └── firestore.py         # Firestore (production)
├── pipeline/
│   └── processor.py         # Standalone image processor
└── scripts/
    ├── init.sql             # Database schema
    └── run_crawler.py       # Entry point
```

## Configuration

Configuration is managed via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `ENV` | `development` | `development` or `production` |
| `DATABASE_URL` | `postgresql://...` | PostgreSQL connection string |
| `MINIO_ENDPOINT` | `localhost:9000` | MinIO endpoint |
| `MINIO_ACCESS_KEY` | `minioadmin` | MinIO access key |
| `MINIO_SECRET_KEY` | `minioadmin` | MinIO secret key |
| `GCP_PROJECT_ID` | - | GCP project (production) |
| `GCS_BUCKET` | - | GCS bucket name (production) |

## Cost Analysis

### Local Development
**$0** - Everything runs in Docker

### Production (GCP)

| Component | 50k images/month | 100k images/month |
|-----------|------------------|-------------------|
| ML Pipeline (FloorplanValidator + Tesseract) | Free | Free |
| GCP Cloud Storage | ~$0.50 | ~$1.00 |
| Firestore | ~$2.00 | ~$4.00 |
| Compute Engine (e2-small) | ~$15.00 | ~$15.00 |
| **Total** | **~$17.50** | **~$20.00** |

## API Usage

### Classify a single image

```python
from classifier import HybridClassifier

classifier = HybridClassifier()

with open("floorplan.jpg", "rb") as f:
    image_data = f.read()

result = classifier.classify(image_data)
print(f"Is floor plan: {result.is_floor_plan}")
print(f"Confidence: {result.confidence:.2%}")
print(f"Method: {result.method}")
```

### Process images programmatically

```python
from pipeline import ImageProcessor

processor = ImageProcessor()

# Process from URL
image = processor.process_image_url(
    property_id="my_property_123",
    image_url="https://example.com/image.jpg",
    portal="manual"
)

if image and image.is_floor_plan:
    print(f"Found floor plan! Confidence: {image.confidence_score:.2%}")
```

## Legal/Ethical Considerations

- Respects `robots.txt` on all portals
- Implements rate limiting (1-2 requests/second)
- Only stores publicly available data
- Consider reaching out to portals for API access
- Ensure GDPR compliance for any personal data

## License

MIT
