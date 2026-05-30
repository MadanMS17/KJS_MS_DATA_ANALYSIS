import os
import json
from groq import Groq

def generate_ai_executive_summary(metrics_dict):
    """
    Sends the aggregated JSON metrics to Groq Cloud API to write an executive analysis.
    Uses llama-3.3-70b-versatile as primary and llama-3.1-8b-instant as fallback.
    Only aggregated numbers are sent; no customer or raw sales rows.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    
    if not api_key:
        print("Warning: GROQ_API_KEY environment variable not found. Using placeholder insights.")
        return (
            "• Strong performance overall, with total revenue reaching Rs. "
            f"{metrics_dict['overall']['total_revenue']:,} driven by consistent demand in metal categories.\n"
            f"• The top-performing category is **{metrics_dict['insights_metadata']['top_category_name']}**, "
            f"while **{metrics_dict['insights_metadata']['top_material_by_revenue']}** remains the preferred metal choice.\n"
            f"• Week-over-week growth is calculated at **{metrics_dict['overall']['wow_growth_pct']}%**, indicating "
            f"a steady positive sales trajectory for the reporting period.\n"
            f"• Average transaction value stands at Rs. {metrics_dict['overall']['average_transaction_value']:,} with "
            f"making charges contributing Rs. {metrics_dict['overall']['total_making_charges']:,} to store margins."
        )
        
    system_prompt = """
ROLE & CONTEXT:
You are a Senior Retail Financial Consultant specializing in luxury jewelry group operations (specifically KJS Jewellery Group). You are preparing a concise executive performance analysis for the Chief Executive Officer (CEO) and Chief Financial Officer (CFO). 

ANALYTICAL OBJECTIVES:
Your report must analyze the daily retail transaction data summarized in the provided JSON payload. Specifically, focus on:
1. Sales Velocity & Revenue Trends: Evaluate monthly total sales, average ticket size (average transaction value), and week-over-week (WoW) growth.
2. Product Mix & Profit Margin: Analyze the category breakdown. Quantify how much revenue was generated from "Making Charges" (the premium value-added component that represents raw margins) compared to the base gold pass-through value.
3. Price Sensitivity (Price Elasticity of Demand): Review the calculated price elasticity alert in the JSON. Comment on how gold rate drops correlated with buyer volumes.

OUTPUT RULES & STYLISTIC CONSTRAINTS:
- Format your response as exactly 3 to 4 high-impact bullet points.
- Use bold markdown (e.g., **Rs. 8.00 Crores** or **Rs. 10.18 Lakhs**) to highlight key metrics, percentages, or critical dates.
- ALWAYS use the pre-formatted strings provided in the JSON (like 'total_revenue_formatted', 'total_making_charges_formatted', 'average_transaction_value_formatted', or 'top_category_revenue_formatted') when discussing money values to prevent mathematical conversion errors. Do not calculate Crore/Lakh divisions yourself.
- Keep the tone objective, quantitative, and tailored for C-suite decision-makers. Avoid flowery language or generic padding.
- Ground all numbers strictly in the provided JSON. Do not extrapolate, invent, or generalize.
- Reference the Indian rupee (Rs.) values clearly using the pre-formatted variables.
"""
    
    user_prompt = f"""
Input processed metrics dataset for June 2026:
{json.dumps(metrics_dict, indent=2)}
"""

    # Initialize Groq client
    client = Groq(api_key=api_key)

    try:
        print("Invoking Groq API primary model: llama-3.3-70b-versatile...")
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            max_tokens=600
        )
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        print(f"Primary model Llama 3.3 70B failed: {e}. Attempting fallback Llama 3.1 8B...")
        try:
            response = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model="llama-3.1-8b-instant",
                temperature=0.2,
                max_tokens=600
            )
            return response.choices[0].message.content.strip()
        except Exception as err:
            print(f"Groq API fallback model also failed: {err}. Using default insights.")
            return (
                f"• Total revenue recorded at Rs. {metrics_dict['overall']['total_revenue']:,} over a "
                f"{metrics_dict['overall']['reporting_period_days']}-day period.\n"
                f"• Category **{metrics_dict['insights_metadata']['top_category_name']}** led customer interest, "
                f"contributing the highest proportion of retail sales value.\n"
                f"• Making charges accounted for Rs. {metrics_dict['overall']['total_making_charges']:,} in premium billing.\n"
                f"• WoW sales trend registered at **{metrics_dict['overall']['wow_growth_pct']}%** change."
            )

if __name__ == "__main__":
    from src.data.gsheet_connector import get_sales_data
    from src.analysis.sales_metrics import compute_sales_metrics
    df = get_sales_data()
    metrics = compute_sales_metrics(df)
    summary = generate_ai_executive_summary(metrics)
    print("\nGenerated C-Suite Summary:")
    print(summary)
