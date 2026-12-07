import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("hospital.db")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")

CORE_DEPARTMENTS = [
    ("Emergency", "24/7 Trauma, Triage & Emergency Care"),
    ("ICU", "Intensive Care & Critical Monitoring"),
    ("Cardiology", "Heart Care & Cardiac Diagnostics"),
    ("Radiology", "Imaging, X-Ray & Diagnostic Scans"),
    ("General Medicine", "General Consultations & Ward Care"),
    ("Pharmacy & OPD", "Outpatient Desk & Medicine Dispensing"),
]


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db(auto_seed=True):
    with connect() as con:
        con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        # Auto-migrate existing hospital.db if older schema was present
        cols = [row["name"] for row in con.execute("PRAGMA table_info(emergency_records)").fetchall()]
        if "symptom" not in cols:
            con.execute("ALTER TABLE emergency_records ADD COLUMN symptom TEXT DEFAULT 'Chest Pain'")
        if "severity" not in cols:
            con.execute("ALTER TABLE emergency_records ADD COLUMN severity TEXT DEFAULT 'Critical'")

        doc_cols = [row["name"] for row in con.execute("PRAGMA table_info(doctors)").fetchall()]
        if "availability" not in doc_cols:
            con.execute("ALTER TABLE doctors ADD COLUMN availability TEXT DEFAULT '09:00 AM - 05:00 PM'")

        for d, desc in CORE_DEPARTMENTS:
            con.execute(
                "INSERT OR IGNORE INTO departments(name, description) VALUES(?, ?)",
                (d, desc)
            )

    if auto_seed and not get_patients():
        load_demo_data()


def _rows(query, params=()):
    with connect() as con:
        return [dict(r) for r in con.execute(query, params).fetchall()]


def add_patient(pid, name, age, gender, phone, note):
    with connect() as con:
        con.execute(
            "INSERT INTO patients(patient_id,name,age,gender,phone,note) VALUES(?,?,?,?,?,?)",
            (pid, name, age, gender, phone, note)
        )


def get_patients():
    return _rows("SELECT * FROM patients ORDER BY created_at DESC")


def search_patient(pid):
    patient_index = {p["patient_id"]: p for p in get_patients()}
    return patient_index.get(pid)


def add_doctor(did, name, specialty, department, availability="09:00 AM - 05:00 PM"):
    with connect() as con:
        con.execute(
            "INSERT INTO doctors(doctor_id,name,specialty,department,availability) VALUES(?,?,?,?,?)",
            (did, name, specialty, department, availability)
        )


def delete_doctor(did):
    with connect() as con:
        con.execute("DELETE FROM appointments WHERE doctor_id=?", (did,))
        con.execute("DELETE FROM doctors WHERE doctor_id=?", (did,))


def get_doctors():
    return _rows("SELECT * FROM doctors ORDER BY name")


def add_department(name, description):
    with connect() as con:
        con.execute("INSERT INTO departments(name,description) VALUES(?,?)", (name, description))


def get_departments():
    return _rows("SELECT * FROM departments ORDER BY name")


def add_appointment(pid, did, when, reason):
    with connect() as con:
        conflict = con.execute(
            "SELECT 1 FROM appointments WHERE doctor_id=? AND appointment_time=? AND status='Scheduled'",
            (did, when)
        ).fetchone()
        if conflict:
            raise ValueError("This doctor already has an appointment at that date and time.")
        con.execute(
            "INSERT INTO appointments(patient_id,doctor_id,appointment_time,reason) VALUES(?,?,?,?)",
            (pid, did, when, reason)
        )


def get_appointments():
    return _rows("""SELECT a.appointment_id, a.patient_id, p.name AS patient_name,
                    a.doctor_id, d.name AS doctor_name, a.appointment_time, a.reason, a.status
                    FROM appointments a JOIN patients p ON p.patient_id=a.patient_id
                    JOIN doctors d ON d.doctor_id=a.doctor_id ORDER BY a.appointment_time""")


def add_bed(bed_id, ward):
    with connect() as con:
        con.execute("INSERT INTO beds(bed_id,ward) VALUES(?,?)", (bed_id, ward))


def get_beds():
    return _rows("""SELECT b.bed_id, b.ward, b.status, b.patient_id, p.name AS patient_name
                    FROM beds b LEFT JOIN patients p ON p.patient_id=b.patient_id ORDER BY b.bed_id""")


def assign_bed(bed_id, patient_id):
    with connect() as con:
        pat = con.execute("SELECT 1 FROM patients WHERE patient_id=?", (patient_id,)).fetchone()
        if not pat:
            raise ValueError("Selected patient does not exist.")
        row = con.execute("SELECT status FROM beds WHERE bed_id=?", (bed_id,)).fetchone()
        if not row or row["status"] != "Available":
            raise ValueError("Bed/room does not exist or is not available.")
        con.execute("UPDATE beds SET status='Occupied', patient_id=? WHERE bed_id=?", (patient_id, bed_id))


def release_bed(bed_id):
    with connect() as con:
        con.execute("UPDATE beds SET status='Available', patient_id=NULL WHERE bed_id=?", (bed_id,))


def add_emergency(patient_id, priority, symptom="Chest Pain", severity="Critical", description=""):
    with connect() as con:
        con.execute(
            "INSERT INTO emergency_records(patient_id,priority,symptom,severity,description) VALUES(?,?,?,?,?)",
            (patient_id, priority, symptom, severity, description)
        )


def get_emergencies():
    return _rows("""SELECT e.emergency_id, e.patient_id, p.name AS patient_name, e.priority,
                    e.symptom, e.severity, e.description, e.status, e.created_at
                    FROM emergency_records e
                    JOIN patients p ON p.patient_id=e.patient_id""")


# --- BILLING & PHARMACY FUNCTIONS (Screen 5) ---
def add_bill(bill_id, patient_id, service, amount, created_time="10:45 AM"):
    with connect() as con:
        con.execute(
            "INSERT INTO billing_records(bill_id,patient_id,service,amount,created_time) VALUES(?,?,?,?,?)",
            (bill_id, patient_id, service, float(amount), created_time)
        )


def get_bills():
    return _rows("SELECT * FROM billing_records ORDER BY rowid DESC")


def get_pharmacy_stock():
    return _rows("SELECT * FROM pharmacy_stock ORDER BY medicine_id")


def add_medicine(medicine_name, stock=50, reorder_level=25):
    clean_name = (medicine_name or "").strip()
    if not clean_name:
        raise ValueError("Medicine name is required.")
    qty = int(stock)
    reorder = int(reorder_level)
    if qty < 0 or reorder < 0:
        raise ValueError("Stock and reorder level cannot be negative.")

    with connect() as con:
        existing = con.execute(
            "SELECT stock FROM pharmacy_stock WHERE LOWER(medicine) = LOWER(?)",
            (clean_name,)
        ).fetchone()
        if existing:
            con.execute(
                "UPDATE pharmacy_stock SET stock = stock + ?, reorder_level = ? WHERE LOWER(medicine) = LOWER(?)",
                (qty, reorder, clean_name)
            )
        else:
            con.execute(
                "INSERT INTO pharmacy_stock(medicine, stock, reorder_level) VALUES(?, ?, ?)",
                (clean_name, qty, reorder)
            )


def restock_medicine(medicine_name, add_qty=50):
    with connect() as con:
        con.execute("UPDATE pharmacy_stock SET stock = stock + ? WHERE medicine=?", (add_qty, medicine_name))


def dispense_medicine(medicine_name, qty=1):
    with connect() as con:
        row = con.execute("SELECT stock FROM pharmacy_stock WHERE medicine=?", (medicine_name,)).fetchone()
        if not row or row["stock"] < qty:
            raise ValueError(f"Insufficient stock for {medicine_name}.")
        con.execute("UPDATE pharmacy_stock SET stock = stock - ? WHERE medicine=?", (qty, medicine_name))


# --- LAB REPORTS & DOCTOR REVIEWS FUNCTIONS ---
def add_lab_report(patient_id, test_name, doctor_id=None, condition_note="", result_value="Pending", status="Pending"):
    clean_pid = (patient_id or "").strip()
    clean_test = (test_name or "").strip()
    if not clean_pid or not clean_test:
        raise ValueError("Patient ID and Lab Test name are required.")
    with connect() as con:
        pat = con.execute("SELECT 1 FROM patients WHERE patient_id=?", (clean_pid,)).fetchone()
        if not pat:
            raise ValueError("Selected patient does not exist.")
        doc_val = doctor_id.strip() if doctor_id and doctor_id.strip() else None
        con.execute(
            """INSERT INTO lab_reports(patient_id, doctor_id, test_name, condition_note, result_value, status)
               VALUES(?, ?, ?, ?, ?, ?)""",
            (clean_pid, doc_val, clean_test, (condition_note or "").strip(), (result_value or "Pending").strip(), status)
        )


def update_lab_report(report_id, result_value, status="Completed"):
    with connect() as con:
        con.execute(
            "UPDATE lab_reports SET result_value=?, status=? WHERE report_id=?",
            ((result_value or "").strip(), status, int(report_id))
        )


def get_lab_reports(patient_id=None):
    if patient_id:
        return _rows(
            """SELECT lr.report_id, lr.patient_id, p.name AS patient_name,
                      lr.doctor_id, d.name AS doctor_name, lr.test_name,
                      lr.condition_note, lr.result_value, lr.status, lr.created_at
               FROM lab_reports lr
               JOIN patients p ON p.patient_id = lr.patient_id
               LEFT JOIN doctors d ON d.doctor_id = lr.doctor_id
               WHERE lr.patient_id = ?
               ORDER BY lr.report_id DESC""",
            (patient_id,)
        )
    return _rows(
        """SELECT lr.report_id, lr.patient_id, p.name AS patient_name,
                  lr.doctor_id, d.name AS doctor_name, lr.test_name,
                  lr.condition_note, lr.result_value, lr.status, lr.created_at
           FROM lab_reports lr
           JOIN patients p ON p.patient_id = lr.patient_id
           LEFT JOIN doctors d ON d.doctor_id = lr.doctor_id
           ORDER BY lr.report_id DESC"""
    )


def add_doctor_review(patient_id, doctor_id, condition_summary, doctor_review, department="General Medicine", follow_up_note=""):
    clean_pid = (patient_id or "").strip()
    clean_did = (doctor_id or "").strip()
    if not clean_pid or not clean_did:
        raise ValueError("Patient and Doctor are required.")
    if not (condition_summary or "").strip() or not (doctor_review or "").strip():
        raise ValueError("Patient condition and doctor review are required.")
    with connect() as con:
        con.execute(
            """INSERT INTO doctor_reviews(patient_id, doctor_id, department, condition_summary, doctor_review, follow_up_note)
               VALUES(?, ?, ?, ?, ?, ?)""",
            (
                clean_pid,
                clean_did,
                department,
                condition_summary.strip(),
                doctor_review.strip(),
                (follow_up_note or "").strip(),
            )
        )


def get_doctor_reviews(patient_id=None):
    if patient_id:
        return _rows(
            """SELECT dr.review_id, dr.patient_id, p.name AS patient_name,
                      dr.doctor_id, d.name AS doctor_name, dr.department,
                      dr.condition_summary, dr.doctor_review, dr.follow_up_note, dr.created_at
               FROM doctor_reviews dr
               JOIN patients p ON p.patient_id = dr.patient_id
               JOIN doctors d ON d.doctor_id = dr.doctor_id
               WHERE dr.patient_id = ?
               ORDER BY dr.review_id DESC""",
            (patient_id,)
        )
    return _rows(
        """SELECT dr.review_id, dr.patient_id, p.name AS patient_name,
                  dr.doctor_id, d.name AS doctor_name, dr.department,
                  dr.condition_summary, dr.doctor_review, dr.follow_up_note, dr.created_at
           FROM doctor_reviews dr
           JOIN patients p ON p.patient_id = dr.patient_id
           JOIN doctors d ON d.doctor_id = dr.doctor_id
           ORDER BY dr.review_id DESC"""
    )


def get_counts():
    with connect() as con:
        return {
            "patients": con.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
            "doctors": con.execute("SELECT COUNT(*) FROM doctors").fetchone()[0],
            "appointments": con.execute("SELECT COUNT(*) FROM appointments").fetchone()[0],
            "available_beds": con.execute("SELECT COUNT(*) FROM beds WHERE status='Available'").fetchone()[0],
            "total_beds": con.execute("SELECT COUNT(*) FROM beds").fetchone()[0],
            "critical_patients": con.execute("SELECT COUNT(*) FROM emergency_records WHERE severity='Critical'").fetchone()[0],
        }


def load_demo_data():
    with connect() as con:
        for d, desc in CORE_DEPARTMENTS:
            con.execute("INSERT OR IGNORE INTO departments(name,description) VALUES(?,?)", (d, desc))

        patients = [
            ("P1028", "Ahmed Raza", 42, "Male", "0300-1112233", "Outpatient consult"),
            ("P1047", "Bilal Tariq", 54, "Male", "0300-2223344", "Acute chest pain"),
            ("P1039", "Sara Malik", 31, "Female", "0300-3334455", "High fever & observation"),
            ("P1041", "Usman Ali", 48, "Male", "0300-4445566", "Cardiac evaluation"),
            ("P1040", "Ayesha Noor", 27, "Female", "0300-5556677", "Migraine & diagnostics"),
            ("P1038", "Zainab Bibi", 63, "Female", "0300-6667788", "Routine checkup"),
            ("P1024", "Hamza Sheikh", 36, "Male", "0300-7778899", "Ward admission Room 1")
        ]
        for p in patients:
            con.execute("INSERT OR IGNORE INTO patients(patient_id,name,age,gender,phone,note) VALUES(?,?,?,?,?,?)", p)

        doctors = [
            ("D1001", "Dr. Khan", "Cardiology", "Cardiology", "09:00 AM - 03:00 PM"),
            ("D1002", "Dr. Robin Kim", "General Medicine", "General Medicine", "10:00 AM - 06:00 PM"),
            ("D1003", "Dr. Sam Lee", "Emergency Medicine", "Emergency", "24/7 On-Call")
        ]
        for doc in doctors:
            con.execute("INSERT OR IGNORE INTO doctors(doctor_id,name,specialty,department,availability) VALUES(?,?,?,?,?)", doc)

        beds = [
            ("Room 1", "General Medicine", "Occupied", "P1024"),
            ("Room 2", "Emergency", "Occupied", "P1047"),
            ("Room 3", "Emergency", "Available", None),
            ("Room 4", "ICU", "Available", None),
            ("Room 5", "ICU", "Available", None),
            ("Room 6", "Cardiology", "Available", None),
            ("Room 7", "General Medicine", "Occupied", "P1039"),
            ("Room 8", "General Medicine", "Available", None),
            ("Room 9", "Cardiology", "Available", None),
            ("Room 10", "General Medicine", "Available", None),
        ]
        for b in beds:
            con.execute("INSERT OR IGNORE INTO beds(bed_id,ward,status,patient_id) VALUES(?,?,?,?)", b)

        emergencies = [
            ("P1047", 95, "Chest Pain", "Critical", "Emergency priority queue", "2026-12-04 10:01:00"),
            ("P1039", 80, "High Fever", "High", "Urgent care", "2026-12-04 10:05:00"),
            ("P1041", 75, "Shortness of Breath", "High", "Cardiology consult", "2026-12-04 10:10:00"),
            ("P1040", 60, "Dizziness", "Medium", "Observation", "2026-12-04 10:15:00"),
            ("P1038", 40, "Minor Injury", "Low", "Outpatient dressing", "2026-12-04 10:20:00"),
        ]
        for pid, prio, sym, sev, desc, ts in emergencies:
            con.execute("""INSERT INTO emergency_records(patient_id,priority,symptom,severity,description,created_at)
                           SELECT ?,?,?,?,?,? WHERE NOT EXISTS (
                               SELECT 1 FROM emergency_records WHERE patient_id=?
                           )""", (pid, prio, sym, sev, desc, ts, pid))

        con.execute("INSERT OR IGNORE INTO billing_records(bill_id,patient_id,service,amount,created_time) VALUES('#B2025-104','P1028','Consultation',2500,'10:40 AM')")

        meds = [
            ("Paracetamol", 120, 30),
            ("Amoxicillin", 15, 25),
            ("Ibuprofen", 200, 30),
            ("ORS", 50, 60)
        ]
        for m, stk, rlvl in meds:
            con.execute("INSERT OR IGNORE INTO pharmacy_stock(medicine,stock,reorder_level) VALUES(?,?,?)", (m, stk, rlvl))
