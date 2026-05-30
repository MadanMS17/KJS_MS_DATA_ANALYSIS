import pandas as pd
import numpy as np

def format_indian_number(number):
    """
    Formats a number to the Indian numbering system (Lakhs/Crores).
    E.g., 80000363.47 -> 8,00,00,363.47
    """
    try:
        if isinstance(number, float):
            if number.is_integer():
                s = str(int(number))
                decimals = ""
            else:
                s = f"{number:.2f}"
                s, decimals = s.split(".")
                decimals = "." + decimals
        else:
            s = str(int(number))
            decimals = ""
            
        if len(s) <= 3:
            return s + decimals
        last_three = s[-3:]
        remaining = s[:-3]
        out = []
        while remaining:
            out.append(remaining[-2:])
            remaining = remaining[:-2]
        return ",".join(reversed(out)) + "," + last_three + decimals
    except Exception:
        return str(number)

def format_to_crores_lakhs(value):
    """Converts a raw rupee value to a human-readable Crore/Lakh text description."""
    if value >= 10000000: # 1 Crore
        return f"Rs. {value / 10000000:.2f} Crores"
    elif value >= 100000: # 1 Lakh
        return f"Rs. {value / 100000:.2f} Lakhs"
    return f"Rs. {format_indian_number(value)}"

def compute_sales_metrics(df):
    """
    Computes key performance indicators (KPIs) and aggregation metrics from the sales DataFrame.
    Includes overall monthly summaries, detailed week-by-week splits, daily gold price trends,
    and a calculated price elasticity correlation focusing on physical gold weight sold (grams).
    """
    # Ensure Date column is datetime type
    df['Date'] = pd.to_datetime(df['Date'])
    
    # Extract dynamic start and end dates
    min_date = df['Date'].min()
    max_date = df['Date'].max()
    
    # Basic Totals
    total_revenue = float(df['Total_Sale_Value'].sum())
    total_weight = float(df['Weight_g'].sum())
    total_making_charges = float(df['Making_Charges'].sum())
    total_transactions = int(len(df))
    
    # Calculate WoW growth (comparing last 7 days to previous 7 days)
    last_7_days = df[df['Date'] > (max_date - pd.Timedelta(days=7))]
    prev_7_days = df[(df['Date'] <= (max_date - pd.Timedelta(days=7))) & 
                     (df['Date'] > (max_date - pd.Timedelta(days=14)))]
                     
    last_7_rev = float(last_7_days['Total_Sale_Value'].sum())
    prev_7_rev = float(prev_7_days['Total_Sale_Value'].sum())
    
    wow_growth_pct = 0.0
    if prev_7_rev > 0:
        wow_growth_pct = round(((last_7_rev - prev_7_rev) / prev_7_rev) * 100, 2)
        
    # Category level aggregation (Monthly) - Sorted Descending
    cat_summary = df.groupby('Category').agg(
        Revenue=('Total_Sale_Value', 'sum'),
        Weight=('Weight_g', 'sum')
    ).reset_index().sort_values(by='Revenue', ascending=False)
    
    category_metrics = []
    for _, row in cat_summary.iterrows():
        category_metrics.append({
            "category": row['Category'],
            "revenue": round(float(row['Revenue']), 2),
            "revenue_formatted": format_to_crores_lakhs(float(row['Revenue'])),
            "weight_g": round(float(row['Weight']), 2),
            "share_pct": round(float(row['Revenue'] / total_revenue) * 100, 2)
        })
        
    # Material level aggregation (Monthly)
    mat_summary = df.groupby('Material').agg(
        Revenue=('Total_Sale_Value', 'sum'),
        Weight=('Weight_g', 'sum')
    ).reset_index()
    
    material_metrics = []
    for _, row in mat_summary.iterrows():
        material_metrics.append({
            "material": row['Material'],
            "revenue": round(float(row['Revenue']), 2),
            "weight_g": round(float(row['Weight']), 2)
        })
        
    # ------------------ Daily Rates & Price Elasticity Calculations ------------------
    daily_grouped = df.groupby('Date').agg(
        Gold_Rate=('Metal_Rate_per_g', 'mean'),
        Txn_Count=('Transaction_ID', 'count'),
        Total_Weight=('Weight_g', 'sum'),
        Revenue=('Total_Sale_Value', 'sum')
    ).sort_index().reset_index()
    
    gold_price_trend = []
    for _, row in daily_grouped.iterrows():
        gold_price_trend.append({
            "date": row['Date'].strftime("%Y-%m-%d"),
            "rate": round(float(row['Gold_Rate']), 2)
        })
        
    # Calculate Day-over-Day percentage changes
    daily_grouped['Rate_Change_Pct'] = daily_grouped['Gold_Rate'].pct_change() * 100
    daily_grouped['Weight_Change_Pct'] = daily_grouped['Total_Weight'].pct_change() * 100
    
    dips = daily_grouped[daily_grouped['Rate_Change_Pct'] < 0]
    
    elasticity_alert = None
    if not dips.empty:
        # Get index row of the maximum rate drop
        max_dip_idx = dips['Rate_Change_Pct'].idxmin()
        max_dip_row = dips.loc[max_dip_idx]
        
        dip_date = max_dip_row['Date']
        dip_pct = round(abs(float(max_dip_row['Rate_Change_Pct'])), 2)
        weight_change_pct = round(float(max_dip_row['Weight_Change_Pct']), 2)
        
        # Pull exact weights for comparison (current day vs. previous day)
        curr_weight = float(max_dip_row['Total_Weight'])
        prev_weight = float(daily_grouped.loc[max_dip_idx - 1, 'Total_Weight']) if max_dip_idx > 0 else curr_weight
        
        if weight_change_pct >= 0:
            msg = f"A {dip_pct}% drop in the Gold rate on {dip_date.strftime('%B %d')} drove a {weight_change_pct}% increase in gold weight sold ({curr_weight:.2f}g vs {prev_weight:.2f}g)."
        else:
            msg = f"A {dip_pct}% drop in the Gold rate on {dip_date.strftime('%B %d')} was accompanied by a {abs(weight_change_pct)}% decline in gold weight sold ({curr_weight:.2f}g vs {prev_weight:.2f}g)."
            
        elasticity_alert = {
            "date": dip_date.strftime("%Y-%m-%d"),
            "price_dip_pct": dip_pct,
            "buying_spike_pct": weight_change_pct, # Renamed internally but evaluates weight change
            "message": msg
        }
    else:
        elasticity_alert = {
            "date": "",
            "price_dip_pct": 0.0,
            "buying_spike_pct": 0.0,
            "message": "No significant price fluctuations were recorded during this period."
        }

    # Define the 4 custom business weeks of June 2026
    weeks_definition = [
        {"week_id": "w1", "label": "Week 1", "start": "2026-06-01", "end": "2026-06-07"},
        {"week_id": "w2", "label": "Week 2", "start": "2026-06-08", "end": "2026-06-14"},
        {"week_id": "w3", "label": "Week 3", "start": "2026-06-15", "end": "2026-06-21"},
        {"week_id": "w4", "label": "Week 4", "start": "2026-06-22", "end": "2026-06-30"}
    ]
    
    weekly_metrics = {}
    
    for w in weeks_definition:
        start_dt = pd.to_datetime(w["start"])
        end_dt = pd.to_datetime(w["end"])
        
        week_df = df[(df['Date'] >= start_dt) & (df['Date'] <= end_dt)]
        week_rev = float(week_df['Total_Sale_Value'].sum())
        week_weight = float(week_df['Weight_g'].sum())
        
        week_cat_summary = week_df.groupby('Category').agg(
            Revenue=('Total_Sale_Value', 'sum'),
            Weight=('Weight_g', 'sum')
        ).reset_index().sort_values(by='Revenue', ascending=False)
        
        cats_data = []
        for _, row in week_cat_summary.iterrows():
            cats_data.append({
                "category": row['Category'],
                "revenue": round(float(row['Revenue']), 2),
                "revenue_formatted": format_to_crores_lakhs(float(row['Revenue'])),
                "weight_g": round(float(row['Weight']), 2),
                "share_pct": round(float(row['Revenue'] / week_rev) * 100, 2) if week_rev > 0 else 0.0
            })
            
        weekly_metrics[w["week_id"]] = {
            "label": w["label"],
            "start_date": w["start"],
            "end_date": w["end"],
            "total_revenue": round(week_rev, 2),
            "total_revenue_formatted": format_to_crores_lakhs(week_rev),
            "total_weight_g": round(week_weight, 2),
            "categories": cats_data
        }
        
    top_cat = category_metrics[0]
    bottom_cat = category_metrics[-1]
    
    best_material = mat_summary.loc[mat_summary['Revenue'].idxmax()]['Material']
    
    metrics = {
        "overall": {
            "total_revenue": round(total_revenue, 2),
            "total_revenue_formatted": format_to_crores_lakhs(total_revenue),
            "total_weight_g": round(total_weight, 2),
            "total_making_charges": round(total_making_charges, 2),
            "total_making_charges_formatted": format_to_crores_lakhs(total_making_charges),
            "transaction_count": total_transactions,
            "average_transaction_value": round(total_revenue / total_transactions, 2) if total_transactions > 0 else 0,
            "average_transaction_value_formatted": format_to_crores_lakhs(total_revenue / total_transactions) if total_transactions > 0 else "Rs. 0",
            "wow_growth_pct": wow_growth_pct,
            "reporting_period_days": int((max_date - min_date).days + 1),
            "start_date": min_date.strftime("%Y-%m-%d"),
            "end_date": max_date.strftime("%Y-%m-%d")
        },
        "by_category": category_metrics,
        "by_material": material_metrics,
        "weekly_breakdown": weekly_metrics,
        "gold_price_trend": gold_price_trend,
        "price_elasticity": elasticity_alert,
        "insights_metadata": {
            "top_category_name": top_cat["category"],
            "top_category_revenue": top_cat["revenue"],
            "top_category_revenue_formatted": format_to_crores_lakhs(top_cat["revenue"]),
            "top_category_share": top_cat["share_pct"],
            "bottom_category_name": bottom_cat["category"],
            "bottom_category_revenue": bottom_cat["revenue"],
            "bottom_category_revenue_formatted": format_to_crores_lakhs(bottom_cat["revenue"]),
            "bottom_category_share": bottom_cat["share_pct"],
            "top_material_by_revenue": best_material
        }
    }
    
    return metrics

if __name__ == "__main__":
    from src.data.gsheet_connector import get_sales_data
    df = get_sales_data()
    metrics = compute_sales_metrics(df)
    print("New elasticity message focusing on weight:")
    print(metrics["price_elasticity"]["message"])
