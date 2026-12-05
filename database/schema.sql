CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    age INTEGER NOT NULL,
    gender TEXT,
    phone TEXT,
    note TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS doctors (
    doctor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    specialty TEXT,
    department TEXT
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    doctor_id TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    reason TEXT,
    status TEXT DEFAULT 'Scheduled',
    FOREIGN KEY(patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY(doctor_id) REFERENCES doctors(doctor_id)
);

CREATE TABLE IF NOT EXISTS beds (
    bed_id TEXT PRIMARY KEY,
    ward TEXT,
    status TEXT DEFAULT 'Available',
    patient_id TEXT,
    FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE IF NOT EXISTS emergency_records (
    emergency_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    priority INTEGER NOT NULL,
    symptom TEXT DEFAULT 'Chest Pain',
    severity TEXT DEFAULT 'Critical',
    description TEXT,
    status TEXT DEFAULT 'Waiting',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE IF NOT EXISTS billing_records (
    bill_id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    service TEXT NOT NULL,
    amount REAL NOT NULL,
    created_time TEXT DEFAULT '10:40 AM',
    FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE IF NOT EXISTS pharmacy_stock (
    medicine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine TEXT NOT NULL UNIQUE,
    stock INTEGER NOT NULL,
    reorder_level INTEGER NOT NULL DEFAULT 25
);