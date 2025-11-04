# Financial Formula Extractor v2.0

A complete rewrite with **DAG + Agentic architecture** for extracting and analyzing financial formulas from loan documents.

## ✨ Key Features

- **Smart PDF Ingestion**: Extracts text with structure preservation
- **Hybrid Feature Enrichment**: Dense embeddings + keyword/cue features + numeric flags
- **AI-Powered Discovery**: Vertex AI (Gemini 1.5 Pro) for intelligent formula detection
- **Fast Formula Extraction**: 1-3 seconds per formula with Vertex AI (vs 30-60s local)
- **Strict JSON Extraction**: Multiple LLM strategies (Vertex AI, local GGUF, hybrid)
- **DAG-based Resolution**: Step-by-step formula calculation
- **Excel/CSV Export**: Professional templates with formulas

## 🏗️ Architecture

### Pipeline (DAG Orchestrator)
```
Upload → Ingest → Chunk → Enrich → Discover → Extract → Verify → Resolve → Export
```

Each node is:
- **Idempotent**: Can be re-run safely
- **Cached**: Results stored with TTL
- **Bounded**: Strict timeouts and budgets

### Components

1. **Ingestion** (`app/core/ingestion.py`)
   - PDF text extraction with PyMuPDF
   - Smart chunking by sections/headings
   - Overlap for context continuity

2. **Enrichment** (`app/core/enrichment.py`)
   - Dense embeddings (SentenceTransformer)
   - Text-stripped embeddings (for number-heavy text)
   - Keyword/cue features ("shall equal", "divide", etc.)
   - Numeric flags (operators, ratios, percentages)
   - Financial patterns (calculations, covenants, exclusions)
   - Section priors (Definitions=1.5x, Covenants=2.0x)
   - Time/unit hints ("TTM", "annual", "monthly")

3. **Discovery** (`app/core/discovery.py`, `app/core/discovery_vertex.py`)
   - **Vertex AI Discovery**: LLM-powered formula identification (smart, accurate)
   - **Rule-based Discovery**: Formula ontology + hybrid scoring (fast fallback)
   - Top-K chunks per formula with confidence

4. **Extraction** (`app/core/extraction_hybrid.py`)
   - **Vertex AI**: Gemini 1.5 Pro (1-3s, accurate, requires GCP)
   - **Local GGUF**: Llama 3 8B Instruct (30-60s, free, offline)
   - **Hybrid Strategy**: Smart routing with fallback
   - Strict JSON schema with auto-repair and validation

5. **Resolution** (`app/core/resolver.py`)
   - Topological sort of operation DAG
   - Execute operations in correct order
   - Step-by-step trace with explanations
   - Missing input detection

6. **Export** (`app/core/exporter.py`)
   - Excel templates with styled sheets
   - CSV for simple cases
   - Resolution reports with full trace

## 🚀 Quick Start

### Setup on AWS EC2
See **[SETUP_AWS.md](SETUP_AWS.md)** for complete setup instructions.

**Quick version:**
```bash
# Clone repository
git clone <your-repo-url>
cd financial-new

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create directories
mkdir -p data/uploads data/processed data/models outputs/formulas outputs/templates logs diskcache

# Download model (optional, for offline mode)
cd models && wget https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf && cd ..

# Configure
cp env.example .env
nano .env  # Edit settings

# Start server
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

### Access UI

- **Web UI**: `http://localhost:8002/static/index.html`
- **API Docs**: `http://localhost:8002/docs`
- **Health Check**: `http://localhost:8002/health`

## 📊 API Endpoints

### Documents

- `POST /api/v1/documents/upload` - Upload PDF and discover formulas
- `GET /api/v1/documents/{doc_id}/status` - Get processing status
- `GET /api/v1/documents/{doc_id}/formulas` - Get discovered formulas

### Formulas

- `POST /api/v1/formulas/extract` - Extract full formula specification
- `POST /api/v1/formulas/resolve` - Calculate formula with input values
- `GET /api/v1/formulas/status` - Check extraction methods availability
- `GET /api/v1/formulas/download-template/{doc_id}/{formula_name}` - Download Excel/CSV template
- `GET /api/v1/formulas/{doc_id}/{formula_name}/details` - Get formula details

## 🧪 Testing

### Test with Sample Document

```bash
# Upload document
curl -X POST "http://localhost:8002/api/v1/documents/upload" \
  -F "file=@/path/to/loan_agreement.pdf"

# Extract formula
curl -X POST "http://localhost:8002/api/v1/formulas/extract" \
  -H "Content-Type: application/json" \
  -d '{"doc_id": "YOUR_DOC_ID", "formula_name": "DSCR"}'

# Calculate
curl -X POST "http://localhost:8002/api/v1/formulas/resolve" \
  -H "Content-Type: application/json" \
  -d '{"doc_id": "YOUR_DOC_ID", "formula_name": "DSCR", "input_values": {"NOI": 100000, "DebtService": 80000}}'
```

## 📁 Project Structure

```
financial-new/
├── app/
│   ├── core/          # Core modules (ingestion, enrichment, discovery, extraction, resolver, exporter)
│   ├── models/        # (Reserved for DB models if needed)
│   ├── api/v1/        # API endpoints
│   ├── schemas/       # Pydantic schemas
│   ├── agents/        # (Reserved for future agentic components)
│   ├── dag/           # DAG orchestrator
│   ├── utils/         # Utilities
│   ├── config.py      # Configuration
│   └── main.py        # FastAPI app
├── data/
│   ├── uploads/       # Uploaded PDFs
│   ├── processed/     # Processed chunks and candidates
│   ├── cache/         # DAG cache
│   └── models/        # LLM models
├── outputs/
│   ├── formulas/      # Extracted formula specs
│   ├── templates/     # Generated templates
│   └── reports/       # Resolution reports
├── static/            # HTML UI
├── logs/              # Application logs
├── tests/             # Unit tests
├── requirements.txt
└── README.md
```

## 🎯 How the Pipeline Works

### Overview
The pipeline processes financial documents through a **DAG (Directed Acyclic Graph)** architecture, where each step is idempotent, cached, and can be executed independently.

### Step-by-Step Process

#### 1. **PDF Upload & Ingestion** (1-2 seconds)
```
User uploads PDF → PyMuPDF extracts text → Structure preserved with page numbers
```
- Extracts all text from PDF
- Maintains page boundaries
- Identifies sections and headings
- **Output**: DocumentMetadata + raw text chunks

#### 2. **Smart Chunking** (1-2 seconds)
```
Raw text → Semantic chunking → Overlapping segments
```
- Splits document into meaningful chunks (512 tokens default)
- Adds overlap (50 tokens) for context continuity
- Preserves sentence boundaries
- **Output**: ChunkMetadata with text, page numbers, and positions

#### 3. **Feature Enrichment** (2-4 seconds)
```
Chunks → Embeddings + Keywords + Numeric Flags + Section Priors
```
For each chunk, generates:
- **Dense Embeddings**: Semantic vectors using SentenceTransformer
- **Text-Stripped Embeddings**: For number-heavy text
- **Keyword Features**: Financial terms ("shall equal", "divide", "ratio")
- **Numeric Flags**: Detects operators, percentages, calculations
- **Section Priors**: Boosts chunks from "Definitions" (1.5x) or "Covenants" (2.0x)
- **Time/Unit Hints**: Detects "TTM", "annual", "monthly"
- **Output**: EnrichedChunk with all features

#### 4. **Formula Discovery** (2-5 seconds)
```
Enriched chunks → Hybrid scoring → Top-K candidates per formula
```
Two methods available:

**Method A: Rule-Based Discovery (Default/Fallback)**
- Searches for known formulas (DSCR, LTV, NOI, Debt Yield, etc.)
- Hybrid scoring: alias match + keyword density + cue features + section priors
- Ranks chunks by relevance
- **Output**: FormulaCandidate list with confidence scores

**Method B: Vertex AI Discovery (Optional - GCP only)**
- Uses Gemini 1.5 Pro to intelligently identify ALL formulas in document
- LLM-powered detection finds even unnamed/custom formulas
- More accurate but requires GCP Vertex AI setup
- **Output**: FormulaCandidate list with LLM-detected formulas

#### 5. **Formula Extraction** (1-60 seconds depending on method)
```
Top candidates → LLM extracts structure → JSON schema → Validated spec
```
Three extraction methods available:

**Method A: Vertex AI (Fast - 1-3 seconds)**
- Uses Gemini 1.5 Pro with strict JSON schema
- Temperature: 0.1 for consistency
- Response format: `application/json`
- **Best for**: Production, speed-critical applications

**Method B: Local GGUF (Slow - 30-60 seconds)**
- Uses Llama 3 8B Instruct (local CPU)
- Grammar-constrained JSON generation
- Auto-repair for malformed JSON
- **Best for**: Offline mode, no API costs

**Method C: Hybrid (Smart)**
- Routes to best available method
- Falls back gracefully if one fails
- **Best for**: Reliability + Performance balance

**Extracted Data**:
```json
{
  "formula_name": "DSCR",
  "full_definition": "Debt Service Coverage Ratio shall mean...",
  "operations": [
    {
      "step": 1,
      "operation": "divide",
      "inputs": ["Net Operating Income", "Annual Debt Service"],
      "output": "DSCR"
    }
  ],
  "variables": [...],
  "threshold": {...}
}
```

#### 6. **Formula Resolution** (Instant)
```
User inputs + Formula spec → DAG execution → Step-by-step calculation
```
- Topologically sorts operations based on dependencies
- Executes calculations in correct order
- Provides step-by-step trace
- Checks against thresholds (if defined)
- **Output**: ResolutionResult with final value and full trace

#### 7. **Excel/CSV Export** (1 second)
```
Formula spec → Professional template → Download
```
- Generates Excel workbook with:
  - Definition sheet (formula description)
  - Variables sheet (inputs needed)
  - Operations sheet (calculation steps)
  - Example sheet (sample calculation)
- Or simple CSV for basic formulas
- **Output**: Downloadable file

### Complete Workflow Example

```
1. Upload loan_agreement.pdf (2s)
   ↓
2. Extract 234 pages → 1,245 chunks (2s)
   ↓
3. Enrich with embeddings + features (3s)
   ↓
4. Discover 12 formulas: DSCR, LTV, NOI, etc. (3s)
   ↓
5. User selects "DSCR" → Extract with Vertex AI (2s)
   ↓
6. User enters: NOI=$100,000, Debt Service=$80,000
   ↓
7. Calculate: DSCR = 100,000 / 80,000 = 1.25 (instant)
   ↓
8. Export to Excel template (1s)
   
Total time: ~13 seconds
```

### Performance by Configuration

| Configuration | Discovery | Extraction | Total Time |
|---------------|-----------|------------|------------|
| **Vertex AI** | Rule-based (3s) | Vertex AI (2s) | ~5-10s |
| **Vertex AI Full** | Vertex AI (5s) | Vertex AI (2s) | ~7-12s |
| **Local GGUF** | Rule-based (3s) | GGUF (45s) | ~50-60s |
| **Hybrid** | Rule-based (3s) | Best available | ~5-60s |

## 🔧 Configuration

Create a `.env` file (or edit `app/config.py`):

### LLM Strategy
- `llm_strategy`: `vertex_ai` (fast, accurate) | `gguf` (slow, free) | `hybrid` (smart routing)
- `fallback_to_gguf`: Fallback to local model if Vertex AI fails (default: `true`)
- `enable_formula_library`: Use pre-defined formulas for known patterns (default: `false`)

### GCP Vertex AI (Optional but Recommended)
- `gcp_project_id`: Your GCP project ID (e.g., `poclease`)
- `gcp_location`: GCP region (default: `us-central1`)
- `gcp_model`: Model name (default: `gemini-1.5-pro`)

### Performance Tuning
- `chunk_max_tokens`: Max tokens per chunk (default: 512)
- `discovery_top_k`: Top chunks per formula (default: 10)
- `extraction_timeout`: LLM timeout in seconds (default: 45)
- `cache_ttl`: Cache expiration in seconds (default: 86400)

### Example `.env` File
```env
LLM_STRATEGY=vertex_ai
GCP_PROJECT_ID=poclease
GCP_LOCATION=us-central1
GCP_MODEL=gemini-1.5-pro
FALLBACK_TO_GGUF=true
```

## 🚨 Differences from v1

| Feature | v1 (Old) | v2 (New) |
|---------|----------|----------|
| Architecture | Linear pipeline | DAG with caching |
| Discovery | Single-pass LLM | AI-powered + rule-based hybrid |
| Extraction | Mixed roles | Multiple LLM strategies |
| LLM Options | Local only | Vertex AI + Local + Hybrid |
| Speed | 30-60s per formula | 1-3s with Vertex AI |
| Parsing | Basic JSON parse | Auto-repair + fallback |
| Resolution | Mock responses | Full DAG execution |
| Export | CSV only | Excel + CSV with formatting |
| UI | Basic HTML | Modern gradient design |
| Performance | ~60-120s per doc | ~5-15s per doc (with Vertex AI) |

## 📝 Notes

- **Flexible LLM Options**: Choose Vertex AI (fast) or local GGUF (free) or hybrid
- **Fallback-ready**: Gracefully handles API failures with local fallback
- **Production-ready**: Designed for GCP VM deployment with Vertex AI
- **Deterministic**: Same input → same output (with caching)
- **Extensible**: Easy to add new operations, formulas, or agents

## 📊 Performance Comparison

| Method | Speed | Cost/Formula | Accuracy | Network Required |
|--------|-------|--------------|----------|------------------|
| **Vertex AI (Gemini 1.5 Pro)** | 1-3s | ~$0.001 | ⭐⭐⭐⭐⭐ | Yes |
| **Local GGUF (Llama 3 8B)** | 30-60s | $0 | ⭐⭐⭐⭐ | No |
| **Hybrid (Smart Routing)** | 1-3s (fallback 30-60s) | ~$0.001 avg | ⭐⭐⭐⭐⭐ | Optional |

## 🐛 Troubleshooting

**LLM model not found?**
```bash
# Download or copy model to:
/home/himanshu/financial-new/data/models/llama-3-8b-instruct.Q4_K_M.gguf
```

**Embedding model slow?**
```bash
# Uses sentence-transformers/all-MiniLM-L6-v2 (fast, 80MB)
# First run downloads model automatically
```

**Port 8002 in use?**
```bash
# Change port in app/main.py or:
python -m uvicorn app.main:app --port 8003
```

## 📄 License

MIT License - See LICENSE file

## 👤 Author

Built with focus on: **Fast • Accurate • Robust • Local-first**




