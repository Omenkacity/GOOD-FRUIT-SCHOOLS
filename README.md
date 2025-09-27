
# 📘 School Results Management System

A full-stack web application for managing student biodata, subjects, and results.
Built with **Flask (Python backend), SQLite (database), HTML/CSS/JS (frontend)**.

---

## ✨ Features

* 📚 **Student Management**: Add and manage student biodata (name, class, photo, etc.).
* 📝 **Subjects Management**: Add subjects offered by the school.
* 🎯 **Results Processing**:

  * Add **CA (Continuous Assessment)** and **Exam scores**.
  * System auto-calculates **Total = CA + Exam**.
  * Auto-computes **Subject Highest Score, Subject Lowest Score, Subject Average**.
  * Assigns **Grades** automatically.
  * Computes **Subject Position (1st, 2nd, 3rd, …)**.
* 📊 **Reports & Summary**:

  * Generate per-student or per-class results.
  * Teacher’s summary view of class performance.
* 🖨 **Print Options**:

  * Print individual student result.
  * Print all students’ results in a class.
* ⚙️ **Config Flags** (Disabled by default):

  * Skew Protection
  * Cold Start Prevention

---

## 🏗 Project Structure

```
school-results-management/
│
├── app.py               # Flask backend (routes + database logic)
├── init_db.py           # (Optional) Initialize database manually
├── school.db            # SQLite database (auto-created if missing)
│
├── templates/           # HTML frontend pages
│   ├── base.html
│   ├── index.html
│   ├── students.html
│   ├── subjects.html
│   ├── results.html
│   └── reports.html
│
├── static/              # Static frontend assets
│   ├── style.css        # Custom styles
│   └── script.js        # Client-side JS
│
└── README.md            # Documentation
```

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/school-results-management.git
cd school-results-management
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate   # (Linux/Mac)
venv\Scripts\activate      # (Windows)
```

### 3. Install dependencies

```bash
pip install flask
```

### 4. Run the database initializer (optional)

```bash
python init_db.py
```

(*Skip this step if you’re letting `app.py` auto-create the database.*)

### 5. Start the server

```bash
python app.py
```

---

## 🌐 Deployment

For deployment on **Vercel**:

* Place all files in your repo.
* Set up Vercel to run `app.py` as the entry point.
* Ensure your `requirements.txt` includes Flask.

---

## 📸 Screenshots

* **Dashboard**
  *(screenshot of admin panel)*

* **Result Sheet**
  *(screenshot showing CA, Exam, Total, Highest, Lowest, Average, Grade, Position)*

---

## 🧮 Grading System

| Score Range | Grade | Remark    |
| ----------- | ----- | --------- |
| 70–100      | A     | Excellent |
| 60–69       | B     | Very Good |
| 50–59       | C     | Good      |
| 45–49       | D     | Fair      |
| 40–44       | E     | Pass      |
| 0–39        | F     | Fail      |

---

## 🛠 Future Improvements

* Authentication (Admin login)
* Multi-school support
* Export results to PDF/Excel
* Graphical performance analytics

---

## 👨‍💻 Author

Developed by **Your Name**
For inquiries, contact: *[your.email@example.com](mailto:your.email@example.com)*
