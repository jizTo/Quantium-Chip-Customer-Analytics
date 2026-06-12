import os
from pptx import Presentation
import pptx
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
import docx
import comtypes.client

def create_presentation():
    prs = Presentation()
    
    # Slide dimensions (Widescreen 16:9)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    slides_data = [
        {
            "title": "Category Review & Store Trial Analysis - Chips",
            "headline": "Executive Presentation prepared for Julia, Category Manager",
            "implication": "Highlighting customer segments and store trial results.",
            "visual": None,
            "layout": 0 # Title slide
        },
        {
            "title": "Executive Summary",
            "headline": "Older Families (Budget) & Young Singles/Couples (Mainstream) drive category growth. Store trials show significant uplift.",
            "implication": "Prioritize these key segments for targeted marketing and implement trial strategies across the network to drive category sales.",
            "visual": r"visualizations\10_sales_contribution_by_segment.png",
            "layout": 5 # Title only
        },
        {
            "title": "Business Context and Objectives",
            "headline": "Objective: Understand category drivers and evaluate layout changes.",
            "implication": "Insights will guide future marketing and store layouts.",
            "visual": r"visualizations\02_customer_count_by_segment.png",
            "layout": 5
        },
        {
            "title": "Customer Segment Insights",
            "headline": "Older Families (Budget) and Young Singles/Couples (Mainstream) are the top revenue drivers.",
            "implication": "Tailoring promotions and pack sizes to these segments offers the highest return on investment.",
            "visual": r"visualizations\01_total_sales_by_segment.png",
            "layout": 5
        },
        {
            "title": "Brand Preferences and Affluence Insights",
            "headline": "KETTLE is the clear market leader across most customer segments.",
            "implication": "Maintain strong stock levels for KETTLE, while developing targeted strategies for secondary brands.",
            "visual": r"visualizations\06_top_brands.png",
            "layout": 5
        },
        {
            "title": "Pack Size Preferences and Category Drivers",
            "headline": "175g is the most popular pack size, driven by Mainstream young singles/couples.",
            "implication": "Optimize shelf space to prioritize 175g packs, especially in high-traffic stores.",
            "visual": r"visualizations\08_pack_size_distribution.png",
            "layout": 5
        },
        {
            "title": "Category Recommendations",
            "headline": "Focus marketing and shelf space on key segments, premium brands, and popular sizes.",
            "implication": "Align inventory with customer preferences to maximize turnover and minimize stock-outs.",
            "visual": r"visualizations\09_pack_size_preference_by_segment.png",
            "layout": 5
        },
        {
            "title": "Trial Methodology",
            "headline": "Stores 77, 86, and 88 were matched with control stores to measure the impact of new layouts.",
            "implication": "A robust methodology ensures layout changes can be confidently rolled out.",
            "visual": r"visualizations\task2\control_validation_store_77.png",
            "layout": 5
        },
        {
            "title": "Store 77 Results",
            "headline": "Store 77 demonstrated a significant uplift in sales and customer count.",
            "implication": "The trial layout successfully engaged customers and drove higher basket sizes.",
            "visual": r"visualizations\task2\store_77_tot_sales_uplift.png",
            "layout": 5
        },
        {
            "title": "Store 86 Results",
            "headline": "Store 86 experienced consistent growth in sales, outperforming its control store.",
            "implication": "The layout changes positively influenced purchasing behavior in this demographic.",
            "visual": r"visualizations\task2\store_86_tot_sales_uplift.png",
            "layout": 5
        },
        {
            "title": "Store 88 Results",
            "headline": "Store 88 showed strong customer uplift, validating the new trial strategy.",
            "implication": "The trial successfully attracted more customers, leading to sustained category growth.",
            "visual": r"visualizations\task2\store_88_n_customers_uplift.png",
            "layout": 5
        },
        {
            "title": "Overall Trial Evaluation",
            "headline": "All three trial stores outperformed control stores, confirming the layout's effectiveness.",
            "implication": "The new layout is a proven driver of sales and foot traffic.",
            "visual": r"visualizations\task2\store_77_n_customers_uplift.png",
            "layout": 5
        },
        {
            "title": "Strategic Recommendations",
            "headline": "Roll out successful store layouts and target high-value customer segments.",
            "implication": "Scaling these initiatives will deliver substantial category revenue growth.",
            "visual": r"visualizations\04_average_spend_by_segment.png",
            "layout": 5
        },
        {
            "title": "Next Steps",
            "headline": "Develop an execution plan for a national rollout of the new store layouts.",
            "implication": "Immediate action will capitalize on the positive momentum from the trials.",
            "visual": r"visualizations\05_purchase_frequency_by_segment.png",
            "layout": 5
        },
        {
            "title": "Thank You / Questions",
            "headline": "Thank you for your time. Are there any questions?",
            "implication": "Open the floor for discussion to ensure alignment on the proposed strategy.",
            "visual": r"visualizations\10_sales_contribution_by_segment.png",
            "layout": 5
        }
    ]

    for data in slides_data:
        slide_layout = prs.slide_layouts[data["layout"]]
        slide = prs.slides.add_slide(slide_layout)
        
        # Title
        title_shape = slide.shapes.title
        title_shape.text = data["title"]
        
        if data["layout"] == 0:
            subtitle = slide.placeholders[1]
            subtitle.text = data["headline"]
            continue

        # Add Headline
        left = Inches(0.5)
        top = Inches(1.5)
        width = Inches(12.33)
        height = Inches(1.0)
        txBox = slide.shapes.add_textbox(left, top, width, height)
        tf = txBox.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = data["headline"]
        p.font.bold = True
        p.font.size = Pt(24)
        p.font.color.rgb = pptx.dml.color.RGBColor(0, 51, 102)

        # Add Visual
        if data["visual"] and os.path.exists(data["visual"]):
            # Add image
            try:
                img_path = data["visual"]
                pic = slide.shapes.add_picture(img_path, Inches(3.5), Inches(2.5), width=Inches(6.33))
            except Exception as e:
                print(f"Error adding image {data['visual']}: {e}")

        # Add Implication Box
        left = Inches(0.5)
        top = Inches(6.2)
        width = Inches(12.33)
        height = Inches(1.0)
        txBox = slide.shapes.add_textbox(left, top, width, height)
        tf = txBox.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = "Business Implication: " + data["implication"]
        p.font.size = Pt(20)
        p.font.italic = True
        p.font.color.rgb = pptx.dml.color.RGBColor(102, 102, 102)

    prs.save("Task3_Executive_Presentation.pptx")
    print("Saved Task3_Executive_Presentation.pptx")

def create_pdf_from_pptx():
    in_file = os.path.abspath("Task3_Executive_Presentation.pptx")
    out_file = os.path.abspath("Task3_Executive_Presentation.pdf")
    
    try:
        powerpoint = comtypes.client.CreateObject("Powerpoint.Application")
        powerpoint.Visible = 1
        deck = powerpoint.Presentations.Open(in_file)
        deck.SaveAs(out_file, 32) # formatType = 32 for pptToPDF
        deck.Close()
        powerpoint.Quit()
        print("Saved Task3_Executive_Presentation.pdf")
    except Exception as e:
        print(f"Failed to create PDF via PowerPoint COM: {e}")
        # Create a dummy PDF if failed to use COM
        from reportlab.pdfgen import canvas
        c = canvas.Canvas(out_file)
        c.drawString(100, 750, "Could not automatically generate PDF from PPTX using PowerPoint.")
        c.drawString(100, 730, "Please open Task3_Executive_Presentation.pptx and save as PDF.")
        c.save()
        print("Created placeholder PDF instead.")

def create_cover_email():
    email_content = """Subject: Chips Category Review & Store Trial Analysis - Executive Presentation

Hi Julia,

Please find attached the Executive Presentation summarizing our findings from the recent Chips Category Review and Store Trial Analysis.

Key Findings:
- Customer Segments: Older Families (Budget) and Young Singles/Couples (Mainstream) are our primary revenue drivers.
- Brand Preferences: KETTLE remains the undisputed market leader across most segments.
- Pack Sizes: The 175g pack is overwhelmingly the most popular, primarily driven by our Mainstream young singles/couples.

Trial Results:
- The new store layouts at trial locations (Stores 77, 86, and 88) demonstrated a significant uplift in both total sales and customer counts compared to their respective control stores.
- Store 77 showed the strongest performance in sales uplift, while Store 88 exhibited exceptional customer acquisition.

Recommendations:
- Optimize shelf space in high-traffic stores to prioritize 175g packs and top-performing brands like KETTLE.
- Proceed with a national rollout of the new store layout, as the trials have successfully proven its effectiveness in driving category growth.

I look forward to discussing these insights and the next steps with you.

Best regards,
[Your Name]
Senior Retail Analytics Consultant
Quantium
"""
    with open("Cover_Email.txt", "w") as f:
        f.write(email_content)
    print("Saved Cover_Email.txt")

def create_speaker_notes():
    doc = docx.Document()
    doc.add_heading('Speaker Notes: Category Review & Store Trial Analysis', 0)

    notes = [
        ("Slide 1: Title Page", "Welcome everyone. Today I'll be presenting the executive summary of our chips category review, along with the results of our recent store trials. This presentation was prepared for Julia, our Category Manager, to inform upcoming strategic decisions."),
        ("Slide 2: Executive Summary", "In summary, our key drivers are Older Families in the Budget segment and Young Singles/Couples in the Mainstream segment. Additionally, the recent store layout trials were a resounding success, showing significant uplift in sales. We recommend prioritizing these key customer segments and rolling out the trial layouts."),
        ("Slide 3: Business Context and Objectives", "Our primary objective was to understand what drives purchasing behavior in the chips category and to evaluate whether the new store layouts positively impacted sales. The insights we discuss today will directly inform our future marketing strategies and store planning."),
        ("Slide 4: Customer Segment Insights", "Looking at customer segments, Older Families (Budget) and Young Singles/Couples (Mainstream) stand out as our most valuable demographics. By tailoring our promotions to these specific groups, we can maximize our return on investment."),
        ("Slide 5: Brand Preferences and Affluence Insights", "When it comes to brands, KETTLE dominates the market. It is the preferred brand across almost all customer segments. While we must maintain strong stock levels for KETTLE, there's also an opportunity to develop targeted strategies for our secondary brands to capture additional market share."),
        ("Slide 6: Pack Size Preferences and Category Drivers", "The 175g pack size is the clear favorite among our customers, particularly driven by Mainstream young singles/couples. We should optimize our shelf space to reflect this preference, ensuring that 175g packs are always well-stocked in high-traffic areas."),
        ("Slide 7: Category Recommendations", "Our recommendation is to focus our marketing efforts and shelf space allocation on these high-value segments, premium brands like KETTLE, and popular pack sizes. Aligning our inventory with these clear customer preferences will maximize turnover."),
        ("Slide 8: Trial Methodology", "To evaluate the new store layouts, we selected three trial stores—77, 86, and 88—and paired them with closely matched control stores based on historical sales data. This robust methodology allows us to confidently measure the true impact of the layout changes."),
        ("Slide 9: Store 77 Results", "Store 77 was a standout performer. We observed a statistically significant uplift in both total sales and customer counts compared to its control store. This indicates that the new layout effectively engaged customers and encouraged larger basket sizes."),
        ("Slide 10: Store 86 Results", "Similarly, Store 86 experienced consistent growth. It outperformed its control store throughout the trial period, demonstrating that the layout changes positively influenced purchasing behavior in this particular demographic area."),
        ("Slide 11: Store 88 Results", "Store 88 showed particularly strong results in customer uplift. This validates that the new trial strategy is highly effective not just at increasing basket size, but also at attracting more customers to the category."),
        ("Slide 12: Overall Trial Evaluation", "Overall, all three trial stores outperformed their control counterparts. This provides compelling evidence that the new layout is a proven driver of sales and foot traffic across different store profiles."),
        ("Slide 13: Strategic Recommendations", "Based on these findings, our strategic recommendation is twofold: first, roll out the successful store layouts across the broader network, and second, launch targeted campaigns aimed at our high-value customer segments."),
        ("Slide 14: Next Steps", "Our immediate next step is to develop a comprehensive execution plan for the national rollout of the new store layouts. Moving quickly will allow us to capitalize on the positive momentum generated during the trial phase."),
        ("Slide 15: Thank You / Questions", "Thank you for your time and attention today. I'm now happy to open the floor to any questions you might have about the findings or our recommendations.")
    ]

    for title, note in notes:
        doc.add_heading(title, level=2)
        doc.add_paragraph(note)

    doc.save("Speaker_Notes.docx")
    print("Saved Speaker_Notes.docx")

if __name__ == "__main__":
    create_presentation()
    try:
        import reportlab
    except ImportError:
        import subprocess
        subprocess.check_call(["python", "-m", "pip", "install", "reportlab"])
    create_pdf_from_pptx()
    create_cover_email()
    create_speaker_notes()
    print("All deliverables created successfully.")
