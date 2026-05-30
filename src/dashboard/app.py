import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load configurations from .env
load_dotenv()

from src.data.gsheet_connector import get_sales_data
from src.analysis.sales_metrics import compute_sales_metrics
from src.ai.insights_generator import generate_ai_executive_summary
from src.report.pdf_generator import generate_pdf_report

app = FastAPI(title="KJS Jewellery Dashboard Server")

# Allow CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure folders exist
os.makedirs("src/dashboard/static/css", exist_ok=True)
os.makedirs("src/dashboard/static/js", exist_ok=True)
os.makedirs("src/dashboard/templates", exist_ok=True)

# Mounting static files
app.mount("/static", StaticFiles(directory="src/dashboard/static"), name="static")
templates = Jinja2Templates(directory="src/dashboard/templates")

# Cache configuration for metrics to avoid hitting APIs unnecessarily
_cached_data = {}

def get_latest_metrics_and_insights():
    """Helper to fetch, aggregate and summarize metrics."""
    global _cached_data
    try:
        df = get_sales_data()
        metrics = compute_sales_metrics(df)
        
        # Simple caching based on transaction count to avoid re-generating summary
        cached_count = _cached_data.get("transaction_count", 0)
        current_count = metrics["overall"]["transaction_count"]
        
        if cached_count != current_count or "summary" not in _cached_data:
            summary = generate_ai_executive_summary(metrics)
            # Re-generate pdf report to keep in sync
            pdf_path = "reports/executive_report.pdf"
            generate_pdf_report(metrics, summary, output_path=pdf_path)
            
            _cached_data = {
                "transaction_count": current_count,
                "metrics": metrics,
                "summary": summary
            }
        
        return _cached_data["metrics"], _cached_data["summary"]
    except Exception as e:
        print(f"Error compiling dashboard data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/metrics")
def api_metrics():
    """Returns the latest metrics and AI summary as JSON."""
    metrics, summary = get_latest_metrics_and_insights()
    return {
        "metrics": metrics,
        "summary": summary
    }

@app.get("/download-report")
def download_report():
    """Serves the latest compiled PDF report."""
    pdf_path = "reports/executive_report.pdf"
    if not os.path.exists(pdf_path):
        # Trigger pipeline build to ensure file exists
        get_latest_metrics_and_insights()
    
    if os.path.exists(pdf_path):
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename="KJS_Executive_Report.pdf"
        )
    raise HTTPException(status_code=404, detail="Report PDF not found.")

@app.get("/", response_class=HTMLResponse)
def index_page():
    """Serves the primary dashboard application HTML."""
    html_path = "src/dashboard/templates/index.html"
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h2>Dashboard index.html template is missing.</h2>")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
