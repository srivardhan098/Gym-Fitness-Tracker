# AI Assistance Log – GymTrack Project 3

**CS665 Project 3 | Generative AI Disclosure**

---

## Entry 1

**Tool:** Claude (Anthropic – claude.ai)

**Prompt:**
> "I submitted these files in project 2 as DDL, DML, and DQL. Now my professor asked me to continue with that project. I have attached the additional info requirement. Help me proceed with project 3 from scratch."

**AI Output Summary:**
Claude analyzed the existing `gym_fitness_tracker.sql` schema and the Project 3 requirements PDF. It generated:
- A complete `app.py` Flask application with SQLAlchemy models reflecting a 3NF-normalized schema (adding `membership_plans` and `muscle_groups` lookup tables)
- All Jinja2 HTML templates (base layout, dashboard, members, memberships, workouts, exercises and their respective CRUD forms)
- `static/css/style.css` and `static/js/main.js`
- `requirements.txt`, `.gitignore`, `README.md`, `NORMALIZATION.md`, and this `AI_LOG.md`

**My Modifications & Verification:**
- Reviewed every model class to confirm foreign keys and `cascade` settings match our actual data relationships.
- Verified the transaction logic in `membership_add()` and `workout_add()` manually traces through the Flask/SQLAlchemy session lifecycle (`.flush()` before commit, `.rollback()` on exception).
- Confirmed all validation functions (`validate_member`, `validate_membership`, `validate_workout`) cover the required fields and edge cases (negative numbers, missing email `@`, empty strings).
- Adjusted seed data dates to match the original Project 2 DML inserts exactly.
- Tested the dynamic exercise row feature in `workout_form.html` to ensure the JavaScript correctly appends/removes rows and that `name="exercise_id[]"` arrays are handled properly by Flask's `request.form.getlist()`.
- Verified the normalization report matches the actual schema changes implemented in `app.py`.

---

*All code was reviewed, understood, and tested by the student before submission.*
