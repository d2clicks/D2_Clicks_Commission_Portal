from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from flask_mail import Mail, Message
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
import os



app = Flask(__name__)
# Email configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get("MAIL_USERNAME")  # email from environment
app.config['MAIL_PASSWORD'] = os.environ.get("MAIL_PASSWORD")  # password from environment
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get("MAIL_USERNAME")

mail = Mail(app)

DATABASE = 'data/commissions.db'

TEAM_MEMBERS = ["Arushad Waheed", "Shaan Mohamed", "Mohamed Shaaif", "Mohamed Ayaan"]
# --- Commission calculation function based on your strategy ---
def calculate_commissions(total_profit, attendees):
    num_attended = len(attendees)
    non_attendees = [m for m in TEAM_MEMBERS if m not in attendees]

    # Determine which scenario based on total profit
    if total_profit < 1000:
        thresholds = {
            1: (0.3, 0.5, 0.2),
            2: (0.2, 0.7, 0.1),
            3: (0.15, 0.8, 0.05),
            4: (0.12, 0.88, 0)
        }
    else:
        thresholds = {
            1: (0.4, 0.4, 0.2),
            2: (0.33, 0.52, 0.15),
            3: (0.32, 0.6, 0.08),
            4: (0.3, 0.7, 0)
        }

    bs, main_pool, sec_pool = thresholds[num_attended]
    commissions = {}

    # Calculate for attendees
    for a in attendees:
        commissions[a] = round((total_profit * main_pool) / num_attended, 2)

    # Calculate for non-attendees
    for na in non_attendees:
        if len(non_attendees) > 0:
            commissions[na] = round((total_profit * sec_pool) / len(non_attendees), 2)
        else:
            commissions[na] = 0

    business_saving = round(total_profit * bs, 2)
    return commissions, business_saving


from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

def generate_commission_pdf(event_name, date, total_profit, commissions, business_saving, member_name, member_total, logo_path=None):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # --- HEADER ---
    if logo_path:
        c.drawImage(logo_path, 50, height - 80, width=100, height=50, preserveAspectRatio=True, mask='auto')
    c.setFont("Helvetica-Bold", 18)
    c.drawString(160, height - 50, "D2 Clicks MV")
    c.setFont("Helvetica", 14)
    c.drawString(160, height - 70, f"Event Commission Report")

    # --- EVENT INFO (includes member name here) ---
    c.setFont("Helvetica-Bold", 12)
    y = height - 120
    c.drawString(50, y, f"Commission for: {member_name}")
    y -= 20
    c.drawString(50, y, f"Event: {event_name}")
    y -= 20
    c.drawString(50, y, f"Date: {date}")
    y -= 20
    c.drawString(50, y, f"Total Event Price: {total_profit} MVR")
    y -= 20
    c.drawString(50, y, f"Business Savings: {business_saving} MVR")

    # --- MEMBER EARNED AMOUNT (Green Box) ---
    earned = commissions.get(member_name, 0)
    y -= 40
    box_height = 50
    box_width = width - 100
    c.setFillColor(colors.HexColor("#27ae60"))
    c.roundRect(50, y - box_height, box_width, box_height, 10, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    # Center the text **vertically** using y - box_height + offset
    c.drawCentredString(width/2, y - box_height + (box_height/2) - 7, f"You Earned: {earned} MVR")

    # --- TOTAL MONTH BOX (light grey) ---
    y -= 80
    c.setFillColor(colors.HexColor("#ecf0f1"))
    c.roundRect(50, y - box_height, box_width, box_height, 10, fill=True, stroke=False)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 14)
    # Center vertically
    c.drawCentredString(width/2, y - box_height + (box_height/2) - 7, f"Total This Month: {member_total} MVR")

    # --- TEAM COMMISSIONS (others) ---
    y -= 80
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Team Commissions:")
    y -= 20
    c.setFont("Helvetica", 12)
    for member, amount in commissions.items():
        if member != member_name:
            c.drawString(70, y, f"{member}: {amount} MVR")
            y -= 18

    # --- FOOTER ---
    c.setFont("Helvetica-Oblique", 10)
    c.setFillColor(colors.grey)
    c.drawCentredString(width/2, 30, "D2 Clicks MV - We Are Just a Click Away")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer


# --- Home page: Event recording ---
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # 1. Get form data
        event_name = request.form["event_name"]
        date = request.form["date"]
        total_profit = float(request.form["total_profit"])
        attendees = request.form.getlist("attendees")

        # 2. Calculate commissions
        commissions, business_saving = calculate_commissions(total_profit, attendees)

        # 3. Store event in database
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute(
            "INSERT INTO events (name, date, total_profit, attendees, business_saving) VALUES (?, ?, ?, ?, ?)",
            (event_name, date, total_profit, ",".join(attendees), business_saving)
        )

        # 4. Update each member's monthly commission
        for member in TEAM_MEMBERS:
            amount = commissions.get(member, 0)
            c.execute(
                "UPDATE members SET monthly_commission = monthly_commission + ? WHERE name = ?",
                (amount, member)
            )
        conn.commit()
        conn.close()

        # 5. Send email with PDF to every team member
        TEAM_EMAILS = {
            "Arushad Waheed": "shaanmohamed00@gmail.com",
            "Shaan Mohamed": "shaanmohamed00@gmail.com",
            "Mohamed Shaaif": "shaanmohamed00@gmail.com",
            "Mohamed Ayaan": "shaanmohamed00@gmail.com"
        }

        for member in TEAM_MEMBERS:
            email_address = TEAM_EMAILS[member]

            # Get member's total monthly commission
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("SELECT monthly_commission FROM members WHERE name = ?", (member,))
            member_total = c.fetchone()[0]
            conn.close()

            # Generate personalized PDF
            pdf_file = generate_commission_pdf(
                event_name,
                date,
                total_profit,
                commissions,
                business_saving,
                member_name=member,
                member_total=member_total,
                logo_path="static/logo.png"
            )

            # Create email
            msg = Message(
                subject=f"{event_name} Commission Report",
                recipients=[email_address],
                body=f"Hello {member},\n\nPlease find attached your commission report for {event_name}.\n\nBest regards,\nD2 Clicks MV"
            )

            # Attach PDF and send
            msg.attach(f"{event_name}_commission.pdf", "application/pdf", pdf_file.read())
            mail.send(msg)

        print("Commissions calculated:", commissions)
        print("Business Saving:", business_saving)

        return redirect(url_for("index"))

    return render_template("index.html", team=TEAM_MEMBERS)

# --- Team Dashboard ---
@app.route("/dashboard")
def dashboard():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT name, monthly_commission FROM members")
    members = c.fetchall()

    # Total team commission
    total_team_commission = sum([row[1] for row in members])

    # Total business saving
    c.execute("SELECT SUM(business_saving) FROM events")
    result = c.fetchone()
    total_business_saving = result[0] if result[0] else 0

    conn.close()
    return render_template(
        "dashboard.html",
        members=members,
        total_team_commission=total_team_commission,
        total_business_saving=total_business_saving
    )

# --- Reset monthly commissions ---
@app.route("/reset", methods=["POST"])
def reset():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    # Reset monthly commissions
    c.execute("UPDATE members SET monthly_commission = 0")
    
    # Reset business savings for all events
    c.execute("UPDATE events SET business_saving = 0")
    
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)