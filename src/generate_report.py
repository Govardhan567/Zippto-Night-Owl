from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

styles = getSampleStyleSheet()

styles["Title"].textColor = colors.HexColor("#172B4D")
styles["Heading2"].textColor = colors.HexColor("#172B4D")

doc = SimpleDocTemplate(
    "reports/CFO_memo.pdf",
    pagesize=A4,
    rightMargin=45,
    leftMargin=45,
    topMargin=40,
    bottomMargin=40
)

content = []

def heading(text):
    content.append(
        Paragraph(text, styles["Heading2"])
    )
    content.append(Spacer(1, 5))

def body(text):
    content.append(
        Paragraph(text, styles["BodyText"])
    )
    content.append(Spacer(1, 10))

content.append(
    Paragraph(
        "Zippto Night Owl - CFO Memo",
        styles["Title"]
    )
)

body(
    "Analysis period: 28 September to "
    "22 November 2026"
)

heading("1. Executive Decision")

body(
    "Discontinue blanket free delivery at night and "
    "test targeted offers with city-specific operating "
    "cost improvements. Retain night delivery selectively "
    "while monitoring contribution margin."
)

heading("2. Evidence")

body(
    "<b>Profitability:</b> Night orders lose INR 21.52 "
    "per order, while day orders earn INR 97.17. "
    "Total night contribution loss is approximately "
    "INR 631,513."
)

body(
    "<b>City performance:</b> Hyderabad has the worst "
    "night contribution margin at INR -52.14 per order. "
    "Bengaluru is closest to break-even at INR -1.77."
)

body(
    "<b>Experiment:</b> Free delivery increases night "
    "orders per assigned user by 14.85%, but decreases "
    "margin per order by INR 24.60. The frequency advantage "
    "largely disappears by week 16."
)

heading("3. Risks and Limitations")

body(
    "The experiment covers only eight weeks. A small "
    "customer tenure imbalance exists. Store costs are "
    "allocated fixed costs, and not all costs may be "
    "avoidable. Night repeat behavior does not by itself "
    "prove that free delivery creates long-term habits."
)

heading("4. Recommended Next Actions")

body(
    "Pilot targeted delivery discounts, consolidate "
    "underused night-store capacity, and monitor weekly "
    "margin, retention, conversion and customer experience "
    "before expanding night delivery."
)

doc.build(content)

print("CFO Memo PDF generated successfully!")
