from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from pathlib import Path

OUT = Path(__file__).parent / 'SmartAttend_AI_Project_Report.docx'
BLUE=RGBColor(46,116,181); DARK=RGBColor(31,77,120)

def font(run, size=11, bold=False, color=None, name='Calibri'):
    run.font.name=name; run._element.rPr.rFonts.set(qn('w:ascii'),name); run._element.rPr.rFonts.set(qn('w:hAnsi'),name); run.font.size=Pt(size); run.bold=bold
    if color: run.font.color.rgb=color

def style(doc):
    sec=doc.sections[0]; sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1); sec.header_distance=sec.footer_distance=Inches(.492)
    n=doc.styles['Normal']; n.font.name='Calibri'; n._element.rPr.rFonts.set(qn('w:ascii'),'Calibri'); n.font.size=Pt(11); n.paragraph_format.space_after=Pt(8); n.paragraph_format.line_spacing=1.333
    for name,size,before,after,color in [('Heading 1',16,18,10,BLUE),('Heading 2',13,12,6,BLUE),('Heading 3',12,8,4,DARK)]:
        s=doc.styles[name]; s.font.name='Calibri'; s.font.size=Pt(size); s.font.color.rgb=color; s.font.bold=True; s.paragraph_format.space_before=Pt(before); s.paragraph_format.space_after=Pt(after)
    header=sec.header.paragraphs[0]; header.text='SmartAttend AI  |  Project Report'; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT; font(header.runs[0],9,False,RGBColor(100,110,120))
    footer=sec.footer.paragraphs[0]; footer.text='AI-Based Smart Attendance System Using Pattern Recognition'; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(footer.runs[0],9,False,RGBColor(100,110,120))

def p(doc, text='', bold_lead=None):
    para=doc.add_paragraph();
    if bold_lead and text.startswith(bold_lead):
        r=para.add_run(bold_lead); font(r,11,True); r=para.add_run(text[len(bold_lead):]); font(r)
    else: r=para.add_run(text); font(r)
    return para

def heading(doc, text, level=1): doc.add_heading(text,level=level)
def bullet(doc,text):
    para=doc.add_paragraph(style='List Bullet'); r=para.add_run(text); font(r); return para
def table(doc, headers, rows):
    t=doc.add_table(rows=1, cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.LEFT
    for i,h in enumerate(headers):
        c=t.rows[0].cells[i]; c.text=h; c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for r in c.paragraphs[0].runs: font(r,10,True,RGBColor(20,50,80))
    for row in rows:
        cells=t.add_row().cells
        for i,val in enumerate(row):
            cells[i].text=str(val); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for r in cells[i].paragraphs[0].runs: font(r,9)
    doc.add_paragraph()
    return t

doc=Document(); style(doc)
# Cover
for _ in range(5): doc.add_paragraph()
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=para.add_run('PROJECT REPORT'); font(r,14,True,BLUE)
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=para.add_run('AI-BASED SMART ATTENDANCE SYSTEM\nUSING PATTERN RECOGNITION'); font(r,25,True,DARK)
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=para.add_run('SmartAttend AI'); font(r,16,False,BLUE)
for _ in range(5): doc.add_paragraph()
for line in ['Submitted in partial fulfillment of the requirements for the degree of','Bachelor of Technology','Computer Science and Engineering','Symbiosis Institute of Technology (SIT)','Academic Batch: 2023–2027','','Submitted by: Akash [SITCSE23001]','Under the guidance of: Dr. Priya Sharma']:
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=para.add_run(line); font(r,12, line.startswith('Bachelor') or line.startswith('Submitted by') or line.startswith('Under'), DARK if line.startswith('Bachelor') else None)
doc.add_page_break()
heading(doc,'Certificate',1); p(doc,'This is to certify that the project entitled “AI-Based Smart Attendance System Using Pattern Recognition” is a bona fide work carried out by Akash under the guidance of Dr. Priya Sharma in partial fulfillment of the requirements for the award of the Bachelor of Technology degree at Symbiosis Institute of Technology (SIT).'); p(doc,'Guide Signature: ____________________       Head of Department: ____________________')
heading(doc,'Declaration',1); p(doc,'I hereby declare that this report is my original work and has not been submitted elsewhere for any degree or diploma. All sources used have been acknowledged.'); p(doc,'Student Signature: ____________________')
heading(doc,'Acknowledgement',1); p(doc,'I express sincere gratitude to Dr. Priya Sharma, the faculty members of the Computer Science and Engineering Department at Symbiosis Institute of Technology (SIT), and the classmates who voluntarily participated in the prototype evaluation. Their guidance and support made this work possible.')
heading(doc,'Abstract',1); p(doc,'Manual attendance consumes instructional time and can be inaccurate when records are maintained by hand. SmartAttend AI is a local, offline attendance prototype that identifies enrolled students from webcam images and records their presence in a secure local database. The system uses Haar-cascade face detection and the Local Binary Patterns Histograms (LBPH) algorithm for face pattern recognition. A Flask dashboard supports administrator login, student enrollment, consent-aware sample capture, model training, live attendance, record review, CSV reporting, and biometric-data deletion. The design intentionally rejects unknown faces, applies a configurable recognition threshold, and prevents duplicate daily entries. The project demonstrates a practical pattern-recognition workflow suitable for a small classroom demonstration while recognizing the privacy, fairness, and deployment limitations of biometric systems.')
heading(doc,'Table of Contents',1); p(doc,'1. Introduction\n2. Literature Review\n3. Requirements and Feasibility\n4. System Design and Methodology\n5. Implementation\n6. Testing and Results\n7. Limitations, Ethics and Future Scope\n8. Conclusion\nReferences\nAppendix')
heading(doc,'1. Introduction',1); heading(doc,'1.1 Problem Statement',2); p(doc,'Traditional roll-call attendance is slow, interrupts teaching, and creates opportunities for recording errors or proxy attendance. A classroom needs a quick way to identify enrolled participants while retaining instructor control and an auditable record.')
heading(doc,'1.2 Objectives',2)
for x in ['Develop an offline webcam-based attendance system using face pattern recognition.','Capture consented face samples and train an LBPH recognizer locally.','Provide a web dashboard for student, subject, record, and report management.','Prevent unknown-face and duplicate-attendance entries.','Export attendance records for academic review and preserve privacy controls.']: bullet(doc,x)
heading(doc,'1.3 Scope',2); p(doc,'The prototype is intended for local demonstration on a Windows laptop with a webcam. It supports a single administrator and a modest enrolled group. It is not a production surveillance system, cloud service, or substitute for institution-approved attendance policy.')
heading(doc,'2. Literature Review',1); p(doc,'Face recognition commonly follows a detection, feature-extraction, comparison, and decision pipeline. Viola and Jones introduced a rapid object-detection framework that supports real-time face detection through Haar-like features and a cascade classifier. Ahonen, Hadid, and Pietikäinen showed that local binary patterns are useful for face description because they encode local texture. OpenCV provides practical implementations of both a Haar cascade and the LBPH recognizer, making them appropriate for an explainable, offline academic prototype.')
heading(doc,'3. Requirements and Feasibility',1); table(doc,['Category','Requirement'],[['Hardware','Windows laptop, integrated or USB webcam, 4 GB RAM minimum'],['Software','Python 3.10+, Flask, OpenCV contrib, SQLite, modern web browser'],['Input','Consented frontal face samples; student and subject details'],['Output','Attendance record, searchable log, percentage summary, CSV export'],['Constraint','Local-only processing; no cloud API or internet required during demo']])
heading(doc,'4. System Design and Methodology',1); heading(doc,'4.1 Architecture',2); p(doc,'The administrator interacts with a Flask dashboard. Student metadata and attendance records are stored in SQLite. Captured grayscale face samples are stored in local dataset folders. The training module builds an LBPH model file. During attendance, the webcam image passes through the Haar detector; detected face regions are normalized and classified by LBPH. Only predictions below the configured distance threshold are written to the attendance table.')
table(doc,['Module','Responsibility'],[['Authentication','Verifies a locally stored password hash before administrative actions.'],['Enrollment','Stores student identity and class metadata.'],['Dataset Capture','Detects and stores a fixed number of consented face samples.'],['Training','Trains and stores the LBPH recognizer.'],['Recognition','Detects a face, predicts a label, compares distance to threshold.'],['Attendance','Writes one record per student, subject, and date.'],['Reports','Filters records, calculates percentage, exports CSV.']])
heading(doc,'4.2 Algorithm',2); p(doc,'LBPH compares local texture patterns. For every pixel, the intensity of neighboring pixels is compared with the center pixel. The binary comparison pattern is converted to a local code, accumulated into regional histograms, and used as a face descriptor. At prediction time, the model returns an identity label and a distance. A lower distance indicates a more similar face pattern.')
heading(doc,'4.3 Attendance Decision Logic',2)
for x in ['Load the trained model and obtain webcam frames.','Convert each frame to grayscale and detect face rectangles using Haar cascade.','Resize a detected face to 200 × 200 pixels.','Predict label and LBPH distance.','Accept only if distance is at or below the configured threshold.','Check the database uniqueness rule before inserting attendance.','Ignore unknown or duplicate candidates and show an audit message.']: bullet(doc,x)
heading(doc,'5. Implementation',1); p(doc,'The application is implemented in Python using Flask for the web layer, SQLite for durable local storage, and OpenCV contrib for computer-vision functions. Passwords are stored using Werkzeug hashing rather than plaintext. The dashboard pages include Login, Dashboard, Students, Subjects, Dataset & Training, Live Attendance, Records, Reports, and Settings.')
heading(doc,'5.1 Database Design',2); table(doc,['Entity','Key fields'],[['Admin','username, password_hash'],['Student','roll_number, name, department, semester, section, active'],['Subject','code, name, class metadata'],['Attendance','student_id, subject_id, attendance_date, marked_at, confidence'],['Model metadata','trained_at, sample_count, student_count, threshold']])
heading(doc,'5.2 User Workflow',2); p(doc,'The instructor signs in, reviews the seeded CSE roster (Akash, Hardik, and Arya) and the three subjects—Health Care Analysis, Predictive Analysis, and Business Intelligence—obtains consent, and captures samples. After training, the instructor selects a subject and starts the webcam scan. Recognized participants are recorded once for the day. The instructor can inspect and correct records, download CSV data, or erase a participant’s samples and records.')
heading(doc,'6. Testing and Results',1); p(doc,'Automated application tests verify login protection, student enrollment, and the database duplicate-attendance constraint. Manual tests should be performed in the actual demonstration environment with consenting participants and recorded in the following table.')
table(doc,['Test case','Expected result','Observed result'],[['Known enrolled face','Recognized below configured threshold; attendance inserted once','[TO BE RECORDED]'],['Unknown face','Label rejected; no attendance insertion','[TO BE RECORDED]'],['Repeated scan','No duplicate entry for same date/subject','Pass (database constraint)'],['No webcam','Clear error message; application remains usable','[TO BE RECORDED]'],['CSV export','Download includes all attendance fields','[TO BE RECORDED]']])
heading(doc,'7. Limitations, Ethics and Future Scope',1); p(doc,'Recognition quality depends on lighting, camera quality, pose, sample diversity, and threshold calibration. LBPH is suitable for a small controlled demonstration but is less robust than modern deep-learning embeddings under major appearance changes. Biometric processing can create privacy, consent, and fairness risks. Therefore, the system processes data locally, uses opt-in participants, rejects unknown faces, permits deletion, and should be used only with instructor oversight.')
heading(doc,'Future Scope',2)
for x in ['Add liveness detection to resist photo-based spoofing.','Support class-session scheduling and multiple faculty accounts.','Use a privacy-reviewed deep embedding model only where permitted.','Add encrypted storage, role-based access, and institutional retention controls.','Evaluate accuracy across lighting, pose, and participant diversity using consented data.']: bullet(doc,x)
heading(doc,'8. Conclusion',1); p(doc,'SmartAttend AI demonstrates that a local pattern-recognition pipeline can automate small-scale classroom attendance while preserving instructor review. The project integrates computer vision, database design, web development, testing, reporting, and privacy controls into a coherent B.Tech PBL prototype. Its strongest educational value is the transparent end-to-end workflow: capture, train, recognize, validate, record, and audit.')
heading(doc,'References',1)
for r in ['P. Viola and M. Jones, “Rapid Object Detection using a Boosted Cascade of Simple Features,” CVPR, 2001.','T. Ahonen, A. Hadid, and M. Pietikäinen, “Face Description with Local Binary Patterns,” ECCV, 2004.','OpenCV Documentation, “Face Recognition with OpenCV,” https://docs.opencv.org/.','Flask Documentation, https://flask.palletsprojects.com/.','SQLite Documentation, https://www.sqlite.org/docs.html.']: p(doc,r)
heading(doc,'Appendix: Viva Demonstration Checklist',1)
for x in ['Show the local login and explain password hashing.','Add or show a consented student record.','Capture samples and explain local-only storage.','Train the LBPH model and explain the threshold.','Scan a known face, then an unknown face.','Show duplicate prevention, records, CSV export, and deletion control.']: bullet(doc,x)
doc.save(OUT); print(OUT)
