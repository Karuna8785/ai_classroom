from pathlib import Path
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from app import Subject, Prediction, student_metrics

OUT=Path("generated_reports"); OUT.mkdir(exist_ok=True)
def export_report(student, fmt):
    attendance,average,weak=student_metrics(student); latest=Prediction.query.filter_by(student_id=student.id).order_by(Prediction.created_at.desc()).first()
    rows=[{"student":student.user.name,"roll_number":student.roll_number,"attendance_percent":attendance,"average_marks":average,"risk":latest.risk_level if latest else "Not generated","weak_subjects":", ".join(weak)}]
    stamp=datetime.utcnow().strftime("%Y%m%d%H%M%S"); base=OUT/f"report_{student.id}_{stamp}"
    if fmt=="csv":
        path=base.with_suffix(".csv"); pd.DataFrame(rows).to_csv(path,index=False); return path
    if fmt=="xlsx":
        path=base.with_suffix(".xlsx"); pd.DataFrame(rows).to_excel(path,index=False); return path
    if fmt!="pdf": raise ValueError("format must be pdf, csv, or xlsx")
    path=base.with_suffix(".pdf"); pdf=Canvas(str(path),pagesize=A4); pdf.setTitle("AI Smart Classroom Report")
    y=800; pdf.setFont("Helvetica-Bold",18); pdf.drawString(48,y,"AI Smart Classroom Analytics Report"); y-=48
    pdf.setFont("Helvetica",11)
    for label,value in [("Student",student.user.name),("Roll number",student.roll_number),("Department",student.department or "—"),("Attendance",f"{attendance}%"),("Average marks",f"{average}%"),("AI risk",latest.risk_level if latest else "Run a prediction"),("Weak subjects",", ".join(weak) or "None")]: pdf.drawString(48,y,f"{label}: {value}"); y-=25
    pdf.drawString(48,y-15,"Recommendations: maintain attendance, review weak topics weekly, and meet faculty early."); pdf.save(); return path
