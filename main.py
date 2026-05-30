import os
import argparse
from dotenv import load_dotenv

# Load configuration variables from .env file
load_dotenv()

from src.data.gsheet_connector import get_sales_data
from src.analysis.sales_metrics import compute_sales_metrics
from src.ai.insights_generator import generate_ai_executive_summary
from src.report.pdf_generator import generate_pdf_report
from src.report.email_notifier import send_executive_email

def run_pipeline():
    """
    Orchestrates the entire analytics run:
    1. Fetches sales transactions from Google Sheets (or local fallback).
    2. Processes data using Pandas to generate sales/margin metrics.
    3. Triggers the Gemini LLM for executive summaries.
    4. Compiles metrics & insights into a beautiful PDF report.
    5. Dispatches an executive email with the PDF attached.
    """
    print("--------------------------------------------------")
    print("Initiating KJS Jewellery Group Analytics Pipeline...")
    print("--------------------------------------------------")
    
    # 1. Fetch sales transactions
    df = get_sales_data()
    
    # 2. Process data
    metrics = compute_sales_metrics(df)
    print("Sales metrics processed successfully.")
    
    # 3. Request AI executive summary
    print("Generating AI summary insights via Gemini...")
    summary = generate_ai_executive_summary(metrics)
    
    # 4. Generate PDF
    print("Generating PDF report...")
    pdf_path = "reports/executive_report.pdf"
    generate_pdf_report(metrics, summary, output_path=pdf_path)
    
    # 5. Dispatch email
    print("Dispatching executive alert email...")
    send_executive_email(pdf_path, summary)
    
    print("--------------------------------------------------")
    print("Pipeline run completed successfully.")
    print("--------------------------------------------------")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jewellery Business Analytics Pipeline")
    args = parser.parse_args()
    run_pipeline()
