# 🚀 AWS Setup Guide

## Prerequisites
- AWS EC2 instance (Ubuntu 20.04 or 22.04 recommended)
- Python 3.10 or higher
- Git installed
- At least 8GB RAM recommended

## Quick Setup (5 minutes)

### 1. Clone Repository
```bash
git clone <your-github-repo-url>
cd financial-new
```

### 2. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This will install:
- FastAPI + Uvicorn (web framework)
- PyMuPDF, PDFPlumber (PDF processing)
- Sentence-Transformers, Transformers, PyTorch (embeddings & NLP)
- llama-cpp-python (local LLM)
- Google Cloud AI Platform (Vertex AI - optional)
- Pandas, NumPy, OpenPyXL (data processing & Excel export)
- Other utilities

### 4. Create Required Directories
```bash
mkdir -p data/uploads data/processed data/models
mkdir -p outputs/formulas outputs/templates outputs/reports
mkdir -p logs diskcache
```

### 5. Download Local LLM Model (Optional - for offline mode)
```bash
cd models
# Download Llama 3 8B Instruct GGUF (4-bit quantized, ~4.5GB)
wget https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf
cd ..
```

### 6. Configure Environment
```bash
cp env.example .env
nano .env
```

Edit the `.env` file:
```env
# LLM Strategy
LLM_STRATEGY=gguf                    # Use local model only on AWS
FALLBACK_TO_GGUF=true
ENABLE_FORMULA_LIBRARY=false

# Local Model Path
LOCAL_MODEL_PATH=./models/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf

# Server
HOST=0.0.0.0
PORT=8002
```

### 7. Start the Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

Or run in background:
```bash
nohup uvicorn app.main:app --host 0.0.0.0 --port 8002 > server.log 2>&1 &
```

### 8. Test the Installation
```bash
# Health check
curl http://localhost:8002/health

# Check extraction status
curl http://localhost:8002/api/v1/formulas/status
```

## 🌐 Access the Application

### From Browser
- **Web UI**: `http://<your-ec2-public-ip>:8002/static/index.html`
- **API Docs**: `http://<your-ec2-public-ip>:8002/docs`

### Security Group Settings (AWS)
Make sure your EC2 security group allows:
- **Inbound**: Port 8002 from your IP (or 0.0.0.0/0 for public access)
- **Outbound**: All traffic (for downloading models)

## 🔧 Configuration Options

### LLM Strategies

#### 1. Local GGUF Only (Recommended for AWS)
```env
LLM_STRATEGY=gguf
LOCAL_MODEL_PATH=./models/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf
```
- ✅ Free, no API costs
- ✅ Works offline
- ⚠️ Slower (30-60s per formula)
- ⚠️ Requires good CPU

#### 2. Vertex AI (GCP only)
```env
LLM_STRATEGY=vertex_ai
GCP_PROJECT_ID=your-project-id
GCP_MODEL=gemini-1.5-pro
```
- ✅ Fast (1-3s per formula)
- ✅ Accurate
- ⚠️ Requires GCP setup
- ⚠️ Small API costs (~$0.001/formula)

#### 3. Hybrid (Smart routing)
```env
LLM_STRATEGY=hybrid
FALLBACK_TO_GGUF=true
```
- Uses best available method
- Fallback if one fails

## 📊 Performance Tuning

### For CPU-based Instances
```env
# Reduce chunk size for faster processing
CHUNK_MAX_TOKENS=256

# Use smaller context for extraction
EXTRACTION_TOP_K=5
```

### For Memory-constrained Instances
- Use Q4_K_M quantized model (4.5GB)
- Or Q3_K_M for even smaller (3.5GB)

## 🧪 Quick Test

Upload a PDF and test:
```bash
# Upload document
curl -X POST "http://localhost:8002/api/v1/documents/upload" \
  -F "file=@/path/to/your/document.pdf"

# This will return a doc_id like "doc_20231104_123456"

# Extract DSCR formula
curl -X POST "http://localhost:8002/api/v1/formulas/extract" \
  -H "Content-Type: application/json" \
  -d '{"doc_id": "doc_20231104_123456", "formula_name": "DSCR"}'
```

## 🐛 Troubleshooting

### Issue: Model file not found
```bash
# Check if model exists
ls -lh models/

# Download if missing
cd models
wget https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf
```

### Issue: Port 8002 already in use
```bash
# Find process
lsof -ti:8002

# Kill it
kill -9 $(lsof -ti:8002)

# Or use different port
uvicorn app.main:app --host 0.0.0.0 --port 8003
```

### Issue: Out of memory
- Use smaller model (Q3 instead of Q4)
- Reduce `CHUNK_MAX_TOKENS` in .env
- Upgrade to larger instance

### Issue: Slow extraction
- Normal for CPU-based extraction (30-60s per formula)
- Consider GPU instance for faster processing
- Or use Vertex AI on GCP

## 🔒 Security Best Practices

1. **Restrict Port Access**: Only allow your IP in security group
2. **Use HTTPS**: Set up nginx reverse proxy with SSL
3. **Add Authentication**: Implement API key authentication
4. **Regular Updates**: Keep dependencies updated
5. **Backup Data**: Regular backups of `data/` and `outputs/`

## 📝 Directory Structure After Setup

```
financial-new/
├── app/                  # Application code
├── data/
│   ├── uploads/          # Uploaded PDFs (auto-created)
│   ├── processed/        # Processed chunks (auto-created)
│   └── models/           # LLM models (downloaded)
├── outputs/
│   ├── formulas/         # Extracted formulas (auto-created)
│   ├── templates/        # Generated Excel/CSV (auto-created)
│   └── reports/          # Resolution reports (auto-created)
├── logs/                 # Application logs (auto-created)
├── diskcache/            # Cache data (auto-created)
├── static/               # Web UI
├── tests/                # Unit tests
├── .env                  # Your configuration (create this)
├── env.example           # Configuration template
├── requirements.txt      # Python dependencies
├── README.md             # Main documentation
└── SETUP_AWS.md          # This file
```

## ⚡ Auto-Start on Boot (Optional)

Create systemd service:
```bash
sudo nano /etc/systemd/system/financial-extractor.service
```

Add:
```ini
[Unit]
Description=Financial Formula Extractor
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/financial-new
Environment="PATH=/home/ubuntu/financial-new/venv/bin"
ExecStart=/home/ubuntu/financial-new/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8002
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable financial-extractor
sudo systemctl start financial-extractor
sudo systemctl status financial-extractor
```

## 📚 Additional Resources

- **README.md** - Full project documentation
- **API Docs** - http://localhost:8002/docs (interactive Swagger UI)
- **Logs** - `tail -f logs/app.log` for debugging

## 🆘 Need Help?

Check logs:
```bash
# Application logs
tail -f logs/app.log

# Server logs (if running in background)
tail -f server.log
```

Check system resources:
```bash
# CPU and memory usage
htop

# Disk space
df -h
```

