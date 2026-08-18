# utils/pdf_generator.py
from fpdf import FPDF
import os
import sys
import subprocess

class InvoicePDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'HMS Professional - Hospital Invoice', 0, 1, 'C')
        self.ln(10)

def generate_bill_pdf(patient_name, service, amount, bill_id):
    pdf = InvoicePDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    pdf.cell(200, 10, txt=f"Invoice No: {bill_id}", ln=True)
    pdf.cell(200, 10, txt=f"Patient Name: {patient_name}", ln=True)
    pdf.cell(200, 10, txt=f"Service: {service}", ln=True)
    pdf.cell(200, 10, txt=f"Total Amount: {amount} SDG", ln=True)
    pdf.ln(20)
    pdf.cell(200, 10, txt="Thank you for choosing our hospital", ln=True, align='C')
    
    file_name = f"invoice_{bill_id}.pdf"
    pdf.output(file_name)

    # فتح الملف تلقائيًا بعد الحفظ (متوافق مع Windows / macOS / Linux)
    try:
        if os.name == "nt":
            os.startfile(file_name)
        elif sys.platform == "darwin":
            subprocess.run(["open", file_name], check=False)
        else:
            subprocess.run(["xdg-open", file_name], check=False)
    except Exception as e:
        print(f"⚠️ تعذّر فتح الملف تلقائيًا: {e}")

    return file_name