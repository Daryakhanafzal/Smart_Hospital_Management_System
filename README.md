# Smart Hospital Management System

A software-only academic prototype for hospital administration workflows. It demonstrates algorithms and data structures through patient search, appointment scheduling, emergency queue organization, bed allocation, and operational reporting.

> **Important:** This is an educational prototype using synthetic/demo data. It is not a clinical decision-support system, does not diagnose patients, and must not be used to determine real-world triage or treatment.

## 1. Quick start (Windows)

1. Install Python 3.10 or newer.
2. Extract this ZIP.
3. Open the extracted folder in VS Code.
4. Open Terminal > New Terminal.
5. Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

6. Install packages:

```powershell
pip install -r requirements.txt
```

7. Run:

```powershell
streamlit run app.py
```

The browser should open the dashboard. The SQLite database is created automatically at `database/hospital.db`.

## 2. Main features

- Dashboard with summary metrics and charts.
- Patient registration, listing and search (dictionary/hash-table style lookup).
- Doctor and department records.
- Appointment creation with basic doctor time-conflict checking.
- Emergency demo queue using a max-priority heap implemented with Python `heapq`.
- Bed status and assignment management.
- Graph representation of department relationships and BFS traversal.
- Merge sort implementation for appointment ordering.
- Synthetic demo data loader.
- CSV export of patient and appointment tables.

## 3. Project structure

```text
Smart_Hospital_Management_System/
├── app.py
├── requirements.txt
├── README.md
├── algorithms/
│   ├── emergency_heap.py
│   ├── merge_sort.py
│   └── department_graph.py
├── database/
│   ├── db.py
│   └── schema.sql
├── docs/
│   ├── PROJECT_PROPOSAL.md
│   ├── SOFTWARE_ARCHITECTURE.md
│   ├── ALGORITHM_NOTES.md
│   ├── IMPLEMENTATION_ROADMAP.md
│   ├── AI_CODING_GUIDE.md
│   └── TESTING_CHECKLIST.md
├── assets/
│   ├── system_architecture.png
│   └── workflow.png
├── tests/
│   └── test_algorithms.py
└── sample_data/
    └── README.md
```

## 4. Academic scope

The project focuses on algorithms and data structures in hospital administration. If the course strictly requires VLSI design automation, obtain instructor approval because this hospital system does not itself perform VLSI floorplanning, placement, or routing.

## 5. Demo data

Use the **Load demo data** button in the sidebar to insert fictional sample records. These are not real patient records.

## 6. Testing

```powershell
pytest -q
```

## 7. AI-assisted coding

Read `docs/AI_CODING_GUIDE.md`. It contains prompts to ask an AI coding assistant to explain, extend, debug, and document this project. Ask it to work on one file or feature at a time and request tests with every change.

## 8. Before submission

- Run the application and capture genuine screenshots.
- Run the tests and record actual results.
- Replace report placeholders with your student, course, instructor and university details.
- Do not claim performance improvements unless you measured them.
- Ask your instructor to approve the topic for the course.
