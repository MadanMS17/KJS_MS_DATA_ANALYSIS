import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime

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

def format_date_str(date_str):
    """Formats YYYY-MM-DD date string to a clean readable format: e.g. June 01, 2026"""
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return d.strftime("%B %d, %Y")
    except Exception:
        return date_str

def generate_pdf_report(metrics, ai_summary, output_path="reports/executive_report.pdf"):
    """
    Generates a premium, print-ready PDF executive report matching the updated dashboard metrics.
    Includes date headers, KPI cards, AI analysis box, elasticity alerts, highlights cards and weekly breakdowns.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Create Document setup
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom Color Palette
    PRIMARY_COLOR = colors.HexColor("#1A365D")   # Deep navy
    SECONDARY_COLOR = colors.HexColor("#744210") # Gold / Bronze accent
    BG_DARK = colors.HexColor("#F7FAFC")        # Off-white background
    TEXT_COLOR = colors.HexColor("#2D3748")     # Dark charcoal text
    TEAL_ALERT_BG = colors.HexColor("#E6FFFA")  # Light teal background
    TEAL_ALERT_BORDER = colors.HexColor("#319795") # Teal border
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        textColor=PRIMARY_COLOR,
        alignment=TA_CENTER,
        spaceAfter=15
    )
    
    h2_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        textColor=PRIMARY_COLOR,
        spaceBefore=12,
        spaceAfter=6
    )
    
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        textColor=TEXT_COLOR,
        leading=13
    )
    
    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )
    
    card_title_style = ParagraphStyle(
        'CardTitle',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        textColor=colors.HexColor("#718096"),
        alignment=TA_CENTER
    )
    
    card_value_style = ParagraphStyle(
        'CardValue',
        fontName='Helvetica-Bold',
        fontSize=13,
        textColor=PRIMARY_COLOR,
        alignment=TA_CENTER
    )
    
    # Header Title
    overall = metrics['overall']
    start_fmt = format_date_str(overall['start_date'])
    end_fmt = format_date_str(overall['end_date'])
    
    story.append(Paragraph("KJS JEWELLERY GROUP", title_style))
    story.append(Paragraph(f"C-Suite Performance Report | Period: {start_fmt} - {end_fmt}", 
                           ParagraphStyle('Sub', parent=title_style, fontSize=11, textColor=SECONDARY_COLOR, spaceAfter=15)))
    
    # ------------------ KPI Dashboard Cards ------------------
    kpi_data = [
        [
            Paragraph("TOTAL REVENUE", card_title_style),
            Paragraph("WoW GROWTH", card_title_style),
            Paragraph("MAKING PREMIUM", card_title_style),
            Paragraph("TRANSACTIONS", card_title_style)
        ],
        [
            Paragraph(f"Rs. {format_indian_number(overall['total_revenue'])}", card_value_style),
            Paragraph(f"{overall['wow_growth_pct']}%", ParagraphStyle('CardValWow', parent=card_value_style, textColor=colors.HexColor("#38A169") if overall['wow_growth_pct'] >= 0 else colors.HexColor("#E53E3E"))),
            Paragraph(f"Rs. {format_indian_number(overall['total_making_charges'])}", card_value_style),
            Paragraph(f"{overall['transaction_count']}", card_value_style)
        ]
    ]
    
    kpi_table = Table(kpi_data, colWidths=[135, 135, 135, 135])
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_DARK),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TEXTCOLOR', (0,0), (-1,-1), TEXT_COLOR),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 10))
    
    # ------------------ Category Highlights Cards ------------------
    meta = metrics['insights_metadata']
    highlight_data = [
        [
            Paragraph("HIGHEST SELLING CATEGORY", card_title_style),
            Paragraph("LOWEST SELLING CATEGORY", card_title_style)
        ],
        [
            Paragraph(f"<b>{meta['top_category_name']}</b><br/>Rs. {format_indian_number(meta['top_category_revenue'])} ({meta['top_category_share']}%)", card_value_style),
            Paragraph(f"<b>{meta['bottom_category_name']}</b><br/>Rs. {format_indian_number(meta['bottom_category_revenue'])} ({meta['bottom_category_share']}%)", card_value_style)
        ]
    ]
    highlight_table = Table(highlight_data, colWidths=[270, 270])
    highlight_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#FFF5F5")), # Subtle red/rose highlight
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#FED7D7")),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(highlight_table)
    story.append(Spacer(1, 10))
    
    # ------------------ Price Elasticity Alert ------------------
    elasticity = metrics.get('price_elasticity')
    if elasticity:
        story.append(Paragraph("Market Price Elasticity Highlight", h2_style))
        elasticity_content = [
            [Paragraph(f"<b>[PRICE ELASTICITY INSIGHT]</b> {elasticity['message']}", 
                       ParagraphStyle('ElasticityText', parent=body_style, fontSize=9, textColor=TEAL_ALERT_BORDER))]
        ]
        elasticity_table = Table(elasticity_content, colWidths=[540])
        elasticity_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), TEAL_ALERT_BG),
            ('BOX', (0,0), (-1,-1), 1, TEAL_ALERT_BORDER),
            ('LEFTPADDING', (0,0), (-1,-1), 12),
            ('RIGHTPADDING', (0,0), (-1,-1), 12),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(elasticity_table)
        story.append(Spacer(1, 10))

    # ------------------ AI Executive Commentary ------------------
    story.append(Paragraph("AI Executive Commentary", h2_style))
    
    ai_box_content = []
    for line in ai_summary.split("\n"):
        line = line.strip()
        if not line:
            continue
        clean_line = line.lstrip("•-* ")
        # Robustly replace markdown bold formatting (**text**) with HTML bold tags (<b>text</b>)
        clean_line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', clean_line)
        ai_box_content.append([Paragraph(f"&bull; {clean_line}", bullet_style)])
        
    ai_table = Table(ai_box_content, colWidths=[540])
    ai_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#FEFCBF")), # Light gold tint background
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#D69E2E")),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(ai_table)
    story.append(Spacer(1, 10))
    
    # ------------------ Category Breakdown Table ------------------
    story.append(Paragraph("Category Performance Metrics", h2_style))
    
    th_style = ParagraphStyle('TH', fontName='Helvetica-Bold', fontSize=9, textColor=colors.white)
    tr_style = ParagraphStyle('TR', fontName='Helvetica', fontSize=8.5, textColor=TEXT_COLOR)
    
    table_content = [
        [
            Paragraph("Category", th_style),
            Paragraph("Revenue (Rs.)", th_style),
            Paragraph("Volume (grams)", th_style),
            Paragraph("Share of Sales (%)", th_style)
        ]
    ]
    
    for cat in metrics['by_category']:
        table_content.append([
            Paragraph(cat['category'], tr_style),
            Paragraph(f"{format_indian_number(cat['revenue'])}", tr_style),
            Paragraph(f"{format_indian_number(cat['weight_g'])}", tr_style),
            Paragraph(f"{cat['share_pct']}%", tr_style)
        ])
        
    metrics_table = Table(table_content, colWidths=[135, 135, 135, 135])
    metrics_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_DARK]),
    ]))
    story.append(metrics_table)
    story.append(Spacer(1, 10))

    # ------------------ Weekly Operations Summary Table ------------------
    story.append(Paragraph("Weekly Operations Summary", h2_style))
    
    weekly_content = [
        [
            Paragraph("Week", th_style),
            Paragraph("Date Range", th_style),
            Paragraph("Revenue (Rs.)", th_style),
            Paragraph("Volume (grams)", th_style)
        ]
    ]
    
    weekly_data = metrics.get('weekly_breakdown', {})
    for w_id, w_info in weekly_data.items():
        start_w = datetime.strptime(w_info["start_date"], "%Y-%m-%d").strftime("%b %d")
        end_w = datetime.strptime(w_info["end_date"], "%Y-%m-%d").strftime("%b %d")
        weekly_content.append([
            Paragraph(w_info["label"], tr_style),
            Paragraph(f"{start_w} - {end_w}", tr_style),
            Paragraph(f"{format_indian_number(w_info['total_revenue'])}", tr_style),
            Paragraph(f"{format_indian_number(w_info['total_weight_g'])}", tr_style)
        ])
        
    weekly_table = Table(weekly_content, colWidths=[110, 130, 150, 150])
    weekly_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SECONDARY_COLOR),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_DARK]),
    ]))
    story.append(weekly_table)
    
    # Build Document
    doc.build(story)
    print(f"Executive PDF generated successfully at {output_path}")
    return output_path

if __name__ == "__main__":
    from src.data.gsheet_connector import get_sales_data
    from src.analysis.sales_metrics import compute_sales_metrics
    from src.ai.insights_generator import generate_ai_executive_summary
    df = get_sales_data()
    metrics = compute_sales_metrics(df)
    summary = generate_ai_executive_summary(metrics)
    generate_pdf_report(metrics, summary)
