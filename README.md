# GymTrack – Fitness Tracker Web Application

**CS665 Project 3** | Full-Stack Python/Flask Application  
Continuation of Project 2 (Database Design)

---

## Project Description

GymTrack is a full-stack web application for managing a gym's members, memberships, workouts, and exercise library. It is built with Python/Flask on the backend and Bootstrap 5 on the frontend, using SQLAlchemy as the ORM. The application implements all CRUD operations across multiple related tables, enforces data validation, and demonstrates SQL transaction logic.

**Who it's for:** Gym administrators who need to track member sign-ups, manage membership plans, and log workout activity.

---

## Tech Stack

| Layer       | Technology                      |
|-------------|---------------------------------|
| Language    | Python 3.11+                    |
| Framework   | Flask 3.x                       |
| ORM         | Flask-SQLAlchemy / SQLAlchemy 2 |
| Database    | SQLite (dev) / MySQL (prod)     |
| Frontend    | HTML5, Bootstrap 5.3, Jinja2    |
| Version Ctrl| Git                             |

---

## Installation Instructions

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd gym_tracker
```

### 2. Create and Activate a Virtual Environment
```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Variables (Optional)
Create a `.env` file for production settings:
```
SECRET_KEY=your-secret-key-here
DATABASE_URL=mysql+pymysql://user:pass@localhost/gymtrack
```

---

## Database Setup

### Option A – SQLite (default, zero config)
The app auto-creates `instance/gym_tracker.db` and seeds sample data on first run.

### Option B – MySQL
1. Create a MySQL database named `gymtrack`.
2. Set `DATABASE_URL` in your `.env` file.
3. Run the app once; SQLAlchemy will create all tables automatically.
4. To import the original Project 2 schema instead:
```bash
mysql -u root -p gymtrack < gym_fitness_tracker.sql
```

---

## Usage – Running the App

```bash
# Make sure venv is active
python app.py
```

Then open your browser at: **http://127.0.0.1:5000**

### Main Features

| Route | Feature |
|-------|---------|
| `/` | Summary Dashboard with aggregate stats |
| `/members` | List, add, edit, delete members |
| `/members/<id>` | Member detail with workout & membership history |
| `/memberships` | Manage memberships with transaction-backed creation |
| `/workouts` | Log workouts with inline exercise tracking |
| `/exercises` | Exercise library CRUD |

---

## Key Technical Features

### Multi-Table CRUD
Full Create/Read/Update/Delete across `members`, `memberships`, `workouts`, and `exercise_library`.

### Relationship Management
One-to-Many: a Member has many Workouts.  
Many-to-Many: Workouts ↔ Exercises via the `workout_exercises` junction table.

### Transaction Logic
Adding a **membership** validates member existence and plan validity before committing.  
Logging a **workout** flushes the workout row to get its ID, then inserts all exercise entries — both steps commit atomically or both roll back.

### Data Validation
Server-side validation prevents empty required fields, invalid emails, negative prices, and zero-duration workouts.

### Summary Dashboard
Uses `COUNT`, `SUM`, and `AVG` aggregates to show total members, active plans, total revenue, average workout duration, and top performers.

---

## Project Structure

```
gym_tracker/
├── app.py                  # Flask app, models, routes
├── requirements.txt
├── .gitignore
├── README.md
├── NORMALIZATION.md
├── AI_LOG.md
├── gym_fitness_tracker.sql # Original Project 2 SQL
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── members.html
    ├── member_form.html
    ├── member_detail.html
    ├── memberships.html
    ├── membership_form.html
    ├── workouts.html
    ├── workout_form.html
    ├── workout_detail.html
    ├── exercises.html
    └── exercise_form.html
```
