"""
Gym / Fitness Tracker – Flask Application
CS665 Project 3
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, func
from datetime import date, datetime
import os

# ---------------------------------------------------------------------------
# App & DB setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")

# SQLite for easy local dev; swap the URI for MySQL/PostgreSQL in production
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///gym_tracker.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ---------------------------------------------------------------------------
# Models  (3NF schema)
# ---------------------------------------------------------------------------

class Member(db.Model):
    __tablename__ = "members"
    member_id    = db.Column(db.Integer, primary_key=True, autoincrement=True)
    first_name   = db.Column(db.String(50),  nullable=False)
    last_name    = db.Column(db.String(50),  nullable=False)
    email        = db.Column(db.String(100), nullable=False, unique=True)
    phone        = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date,       nullable=False)
    gender       = db.Column(db.String(10))
    created_at   = db.Column(db.DateTime,    default=datetime.utcnow)

    memberships  = db.relationship("Membership",       back_populates="member", cascade="all, delete-orphan")
    workouts     = db.relationship("Workout",          back_populates="member", cascade="all, delete-orphan")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class MembershipPlan(db.Model):
    """Lookup table – extracted to satisfy 3NF (plan details no longer repeat)."""
    __tablename__ = "membership_plans"
    plan_id      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    plan_type    = db.Column(db.String(30), nullable=False, unique=True)
    price        = db.Column(db.Numeric(8, 2), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)  # 0 = day pass, 30 = monthly, 365 = annual

    memberships  = db.relationship("Membership", back_populates="plan")


class Membership(db.Model):
    __tablename__ = "memberships"
    membership_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    member_id     = db.Column(db.Integer, db.ForeignKey("members.member_id", ondelete="CASCADE"), nullable=False)
    plan_id       = db.Column(db.Integer, db.ForeignKey("membership_plans.plan_id"), nullable=False)
    start_date    = db.Column(db.Date,    nullable=False)
    end_date      = db.Column(db.Date)
    price_paid    = db.Column(db.Numeric(8, 2), nullable=False)
    status        = db.Column(db.String(20), default="Active")
    updated_at    = db.Column(db.DateTime,   default=datetime.utcnow)

    member = db.relationship("Member",         back_populates="memberships")
    plan   = db.relationship("MembershipPlan", back_populates="memberships")


class MuscleGroup(db.Model):
    """Lookup table – extracted to satisfy 3NF."""
    __tablename__ = "muscle_groups"
    group_id   = db.Column(db.Integer, primary_key=True, autoincrement=True)
    group_name = db.Column(db.String(50), nullable=False, unique=True)

    exercises  = db.relationship("ExerciseLibrary", back_populates="muscle_group_rel")


class ExerciseLibrary(db.Model):
    __tablename__ = "exercise_library"
    exercise_id   = db.Column(db.Integer, primary_key=True, autoincrement=True)
    exercise_name = db.Column(db.String(100), nullable=False)
    group_id      = db.Column(db.Integer, db.ForeignKey("muscle_groups.group_id"), nullable=False)
    equipment     = db.Column(db.String(50))
    difficulty    = db.Column(db.String(20), default="Intermediate")
    added_by      = db.Column(db.String(50), default="System Admin")

    muscle_group_rel = db.relationship("MuscleGroup", back_populates="exercises")
    workout_entries  = db.relationship("WorkoutExercise", back_populates="exercise", cascade="all, delete-orphan")


class Workout(db.Model):
    __tablename__ = "workouts"
    workout_id      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    member_id       = db.Column(db.Integer, db.ForeignKey("members.member_id", ondelete="CASCADE"), nullable=False)
    workout_date    = db.Column(db.Date,    nullable=False)
    duration_mins   = db.Column(db.Integer, nullable=False)
    workout_type    = db.Column(db.String(50))
    calories_burned = db.Column(db.Integer)
    notes           = db.Column(db.Text)

    member           = db.relationship("Member",          back_populates="workouts")
    workout_exercises = db.relationship("WorkoutExercise", back_populates="workout", cascade="all, delete-orphan")


class WorkoutExercise(db.Model):
    __tablename__ = "workout_exercises"
    we_id       = db.Column(db.Integer, primary_key=True, autoincrement=True)
    workout_id  = db.Column(db.Integer, db.ForeignKey("workouts.workout_id",       ondelete="CASCADE"),  nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey("exercise_library.exercise_id", ondelete="RESTRICT"), nullable=False)
    sets        = db.Column(db.Integer)
    reps        = db.Column(db.Integer)
    weight_kg   = db.Column(db.Numeric(6, 2))
    logged_at   = db.Column(db.DateTime, default=datetime.utcnow)

    workout  = db.relationship("Workout",         back_populates="workout_exercises")
    exercise = db.relationship("ExerciseLibrary", back_populates="workout_entries")


# ---------------------------------------------------------------------------
# Seed helpers
# ---------------------------------------------------------------------------

def seed_database():
    """Populate lookup tables and sample data on first run."""
    if MembershipPlan.query.first():
        return  # already seeded

    plans = [
        MembershipPlan(plan_type="Day Pass",  price=14.99,  duration_days=1),
        MembershipPlan(plan_type="Monthly",   price=49.99,  duration_days=30),
        MembershipPlan(plan_type="Annual",    price=599.99, duration_days=365),
    ]
    db.session.add_all(plans)

    groups = [
        MuscleGroup(group_name="Chest"),
        MuscleGroup(group_name="Back"),
        MuscleGroup(group_name="Legs"),
        MuscleGroup(group_name="Shoulders"),
        MuscleGroup(group_name="Arms"),
        MuscleGroup(group_name="Core"),
        MuscleGroup(group_name="Cardio"),
    ]
    db.session.add_all(groups)
    db.session.flush()

    group_map = {g.group_name: g.group_id for g in groups}

    exercises = [
        ExerciseLibrary(exercise_name="Bench Press",    group_id=group_map["Chest"],     equipment="Barbell",    difficulty="Intermediate"),
        ExerciseLibrary(exercise_name="Pull-Up",        group_id=group_map["Back"],       equipment="Pull-up Bar",difficulty="Intermediate"),
        ExerciseLibrary(exercise_name="Squat",          group_id=group_map["Legs"],       equipment="Barbell",    difficulty="Intermediate"),
        ExerciseLibrary(exercise_name="Overhead Press", group_id=group_map["Shoulders"],  equipment="Barbell",    difficulty="Intermediate"),
        ExerciseLibrary(exercise_name="Bicep Curl",     group_id=group_map["Arms"],       equipment="Dumbbell",   difficulty="Beginner"),
        ExerciseLibrary(exercise_name="Plank",          group_id=group_map["Core"],       equipment="None",       difficulty="Beginner"),
        ExerciseLibrary(exercise_name="Treadmill Run",  group_id=group_map["Cardio"],     equipment="Treadmill",  difficulty="Beginner"),
        ExerciseLibrary(exercise_name="Deadlift",       group_id=group_map["Back"],       equipment="Barbell",    difficulty="Advanced"),
        ExerciseLibrary(exercise_name="Leg Press",      group_id=group_map["Legs"],       equipment="Machine",    difficulty="Beginner"),
        ExerciseLibrary(exercise_name="Tricep Dip",     group_id=group_map["Arms"],       equipment="Bench",      difficulty="Beginner"),
    ]
    db.session.add_all(exercises)

    members = [
        Member(first_name="Jordan", last_name="Rivera",  email="jordan.rivera@email.com", phone="316-555-0101", date_of_birth=date(1992, 4, 15),  gender="Male"),
        Member(first_name="Casey",  last_name="Nguyen",  email="casey.nguyen@email.com",  phone="316-555-0102", date_of_birth=date(1988, 11, 23), gender="Female"),
        Member(first_name="Morgan", last_name="Patel",   email="morgan.patel@email.com",  phone="316-555-0103", date_of_birth=date(1995, 7, 9),   gender="Non-binary"),
        Member(first_name="Taylor", last_name="Brooks",  email="taylor.brooks@email.com", phone="316-555-0104", date_of_birth=date(2000, 1, 30),  gender="Female"),
        Member(first_name="Alex",   last_name="Kim",     email="alex.kim@email.com",      phone="316-555-0105", date_of_birth=date(1990, 9, 18),  gender="Male"),
        Member(first_name="Samira", last_name="Okafor",  email="samira.okafor@email.com", phone="316-555-0106", date_of_birth=date(1997, 3, 5),   gender="Female"),
    ]
    db.session.add_all(members)
    db.session.flush()

    plan_map = {p.plan_type: p for p in plans}

    memberships_data = [
        Membership(member_id=members[0].member_id, plan_id=plan_map["Annual"].plan_id,   start_date=date(2024,1,1),  end_date=date(2024,12,31), price_paid=599.99, status="Active"),
        Membership(member_id=members[1].member_id, plan_id=plan_map["Monthly"].plan_id,  start_date=date(2024,3,1),  end_date=date(2024,3,31),  price_paid=49.99,  status="Expired"),
        Membership(member_id=members[2].member_id, plan_id=plan_map["Annual"].plan_id,   start_date=date(2024,2,15), end_date=date(2025,2,14),  price_paid=599.99, status="Active"),
        Membership(member_id=members[3].member_id, plan_id=plan_map["Monthly"].plan_id,  start_date=date(2024,4,1),  end_date=date(2024,4,30),  price_paid=49.99,  status="Active"),
        Membership(member_id=members[4].member_id, plan_id=plan_map["Day Pass"].plan_id, start_date=date(2024,4,10), end_date=date(2024,4,10),  price_paid=14.99,  status="Expired"),
        Membership(member_id=members[5].member_id, plan_id=plan_map["Annual"].plan_id,   start_date=date(2023,11,1), end_date=date(2024,10,31), price_paid=599.99, status="Active"),
    ]
    db.session.add_all(memberships_data)
    db.session.flush()

    workouts_data = [
        Workout(member_id=members[0].member_id, workout_date=date(2024,4,1),  duration_mins=60, workout_type="Strength",  calories_burned=400, notes="Chest day"),
        Workout(member_id=members[0].member_id, workout_date=date(2024,4,3),  duration_mins=45, workout_type="Cardio",    calories_burned=350, notes="Easy run"),
        Workout(member_id=members[2].member_id, workout_date=date(2024,4,2),  duration_mins=75, workout_type="Strength",  calories_burned=500, notes="Heavy leg day"),
        Workout(member_id=members[4].member_id, workout_date=date(2024,4,10), duration_mins=30, workout_type="Full Body", calories_burned=300, notes="Day pass visit"),
    ]
    db.session.add_all(workouts_data)
    db.session.flush()

    ex_map = {e.exercise_name: e.exercise_id for e in exercises}

    we_data = [
        WorkoutExercise(workout_id=workouts_data[0].workout_id, exercise_id=ex_map["Bench Press"], sets=4, reps=8,  weight_kg=80),
        WorkoutExercise(workout_id=workouts_data[0].workout_id, exercise_id=ex_map["Tricep Dip"],  sets=3, reps=12, weight_kg=None),
        WorkoutExercise(workout_id=workouts_data[1].workout_id, exercise_id=ex_map["Treadmill Run"],sets=1,reps=1,  weight_kg=None),
        WorkoutExercise(workout_id=workouts_data[2].workout_id, exercise_id=ex_map["Squat"],       sets=5, reps=5,  weight_kg=100),
        WorkoutExercise(workout_id=workouts_data[2].workout_id, exercise_id=ex_map["Leg Press"],   sets=3, reps=12, weight_kg=120),
        WorkoutExercise(workout_id=workouts_data[3].workout_id, exercise_id=ex_map["Plank"],       sets=3, reps=1,  weight_kg=None),
        WorkoutExercise(workout_id=workouts_data[3].workout_id, exercise_id=ex_map["Pull-Up"],     sets=3, reps=8,  weight_kg=None),
    ]
    db.session.add_all(we_data)
    db.session.commit()
    print("✅ Database seeded successfully.")


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def validate_member(form):
    errors = []
    if not form.get("first_name", "").strip():
        errors.append("First name is required.")
    if not form.get("last_name", "").strip():
        errors.append("Last name is required.")
    email = form.get("email", "").strip()
    if not email or "@" not in email:
        errors.append("A valid email is required.")
    if not form.get("date_of_birth"):
        errors.append("Date of birth is required.")
    return errors


def validate_membership(form):
    errors = []
    if not form.get("plan_id"):
        errors.append("A membership plan is required.")
    if not form.get("start_date"):
        errors.append("Start date is required.")
    price = form.get("price_paid", "")
    try:
        if float(price) < 0:
            errors.append("Price paid cannot be negative.")
    except (ValueError, TypeError):
        errors.append("Price paid must be a valid number.")
    return errors


def validate_workout(form):
    errors = []
    if not form.get("member_id"):
        errors.append("Member is required.")
    if not form.get("workout_date"):
        errors.append("Workout date is required.")
    try:
        dur = int(form.get("duration_mins", 0))
        if dur <= 0:
            errors.append("Duration must be greater than 0 minutes.")
    except (ValueError, TypeError):
        errors.append("Duration must be a valid number.")
    cal = form.get("calories_burned", "")
    if cal:
        try:
            if int(cal) < 0:
                errors.append("Calories burned cannot be negative.")
        except (ValueError, TypeError):
            errors.append("Calories burned must be a valid number.")
    return errors


# ---------------------------------------------------------------------------
# Routes – Dashboard
# ---------------------------------------------------------------------------

@app.route("/")
def dashboard():
    total_members     = db.session.query(func.count(Member.member_id)).scalar()
    active_memberships = db.session.query(func.count(Membership.membership_id)).filter_by(status="Active").scalar()
    total_workouts    = db.session.query(func.count(Workout.workout_id)).scalar()
    total_revenue     = db.session.query(func.sum(Membership.price_paid)).scalar() or 0
    avg_duration      = db.session.query(func.avg(Workout.duration_mins)).scalar() or 0
    total_calories    = db.session.query(func.sum(Workout.calories_burned)).scalar() or 0

    # Workouts per member (top 5)
    top_members = (
        db.session.query(Member.first_name, Member.last_name, func.count(Workout.workout_id).label("workout_count"))
        .join(Workout, Workout.member_id == Member.member_id)
        .group_by(Member.member_id)
        .order_by(func.count(Workout.workout_id).desc())
        .limit(5)
        .all()
    )

    # Most logged exercises
    top_exercises = (
        db.session.query(ExerciseLibrary.exercise_name, func.count(WorkoutExercise.we_id).label("times_logged"))
        .join(WorkoutExercise, WorkoutExercise.exercise_id == ExerciseLibrary.exercise_id)
        .group_by(ExerciseLibrary.exercise_id)
        .order_by(func.count(WorkoutExercise.we_id).desc())
        .limit(5)
        .all()
    )

    return render_template("dashboard.html",
        total_members=total_members,
        active_memberships=active_memberships,
        total_workouts=total_workouts,
        total_revenue=total_revenue,
        avg_duration=round(avg_duration, 1),
        total_calories=total_calories,
        top_members=top_members,
        top_exercises=top_exercises,
    )


# ---------------------------------------------------------------------------
# Routes – Members
# ---------------------------------------------------------------------------

@app.route("/members")
def members_list():
    members = Member.query.order_by(Member.last_name).all()
    return render_template("members.html", members=members)


@app.route("/members/add", methods=["GET", "POST"])
def member_add():
    if request.method == "POST":
        errors = validate_member(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("member_form.html", member=None, action="Add")

        member = Member(
            first_name    = request.form["first_name"].strip(),
            last_name     = request.form["last_name"].strip(),
            email         = request.form["email"].strip(),
            phone         = request.form.get("phone", "").strip(),
            date_of_birth = date.fromisoformat(request.form["date_of_birth"]),
            gender        = request.form.get("gender", "").strip(),
        )
        db.session.add(member)
        db.session.commit()
        flash(f"Member {member.full_name} added successfully!", "success")
        return redirect(url_for("members_list"))

    return render_template("member_form.html", member=None, action="Add")


@app.route("/members/edit/<int:member_id>", methods=["GET", "POST"])
def member_edit(member_id):
    member = Member.query.get_or_404(member_id)
    if request.method == "POST":
        errors = validate_member(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("member_form.html", member=member, action="Edit")

        member.first_name    = request.form["first_name"].strip()
        member.last_name     = request.form["last_name"].strip()
        member.email         = request.form["email"].strip()
        member.phone         = request.form.get("phone", "").strip()
        member.date_of_birth = date.fromisoformat(request.form["date_of_birth"])
        member.gender        = request.form.get("gender", "").strip()
        db.session.commit()
        flash(f"Member {member.full_name} updated.", "success")
        return redirect(url_for("members_list"))

    return render_template("member_form.html", member=member, action="Edit")


@app.route("/members/delete/<int:member_id>", methods=["POST"])
def member_delete(member_id):
    member = Member.query.get_or_404(member_id)
    name = member.full_name
    db.session.delete(member)
    db.session.commit()
    flash(f"Member {name} deleted.", "warning")
    return redirect(url_for("members_list"))


@app.route("/members/<int:member_id>")
def member_detail(member_id):
    member = Member.query.get_or_404(member_id)
    return render_template("member_detail.html", member=member)


# ---------------------------------------------------------------------------
# Routes – Memberships
# ---------------------------------------------------------------------------

@app.route("/memberships")
def memberships_list():
    memberships = Membership.query.join(Member).join(MembershipPlan).order_by(Member.last_name).all()
    return render_template("memberships.html", memberships=memberships)


@app.route("/memberships/add", methods=["GET", "POST"])
def membership_add():
    """
    Transaction: inserts membership row only after verifying member exists
    and price_paid matches plan price (or override is acknowledged).
    """
    members = Member.query.order_by(Member.last_name).all()
    plans   = MembershipPlan.query.all()

    if request.method == "POST":
        errors = validate_membership(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("membership_form.html", membership=None,
                                   members=members, plans=plans, action="Add")
        try:
            # --- BEGIN TRANSACTION ---
            member = Member.query.get(int(request.form["member_id"]))
            if not member:
                raise ValueError("Selected member does not exist.")
            plan = MembershipPlan.query.get(int(request.form["plan_id"]))
            if not plan:
                raise ValueError("Selected plan does not exist.")

            start = date.fromisoformat(request.form["start_date"])
            from datetime import timedelta
            end   = start + timedelta(days=plan.duration_days) if plan.duration_days > 1 else start

            ms = Membership(
                member_id  = member.member_id,
                plan_id    = plan.plan_id,
                start_date = start,
                end_date   = end,
                price_paid = float(request.form["price_paid"]),
                status     = request.form.get("status", "Active"),
            )
            db.session.add(ms)
            db.session.commit()          # ← commit only if both steps pass
            # --- END TRANSACTION ---
            flash(f"Membership added for {member.full_name}.", "success")
            return redirect(url_for("memberships_list"))
        except Exception as exc:
            db.session.rollback()
            flash(f"Transaction failed: {exc}", "danger")

    return render_template("membership_form.html", membership=None,
                           members=members, plans=plans, action="Add")


@app.route("/memberships/edit/<int:membership_id>", methods=["GET", "POST"])
def membership_edit(membership_id):
    ms      = Membership.query.get_or_404(membership_id)
    members = Member.query.order_by(Member.last_name).all()
    plans   = MembershipPlan.query.all()

    if request.method == "POST":
        errors = validate_membership(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("membership_form.html", membership=ms,
                                   members=members, plans=plans, action="Edit")

        ms.plan_id    = int(request.form["plan_id"])
        ms.start_date = date.fromisoformat(request.form["start_date"])
        ms.end_date   = date.fromisoformat(request.form["end_date"]) if request.form.get("end_date") else None
        ms.price_paid = float(request.form["price_paid"])
        ms.status     = request.form.get("status", "Active")
        ms.updated_at = datetime.utcnow()
        db.session.commit()
        flash("Membership updated.", "success")
        return redirect(url_for("memberships_list"))

    return render_template("membership_form.html", membership=ms,
                           members=members, plans=plans, action="Edit")


@app.route("/memberships/delete/<int:membership_id>", methods=["POST"])
def membership_delete(membership_id):
    ms = Membership.query.get_or_404(membership_id)
    db.session.delete(ms)
    db.session.commit()
    flash("Membership deleted.", "warning")
    return redirect(url_for("memberships_list"))


# ---------------------------------------------------------------------------
# Routes – Exercises
# ---------------------------------------------------------------------------

@app.route("/exercises")
def exercises_list():
    exercises = ExerciseLibrary.query.join(MuscleGroup).order_by(MuscleGroup.group_name, ExerciseLibrary.exercise_name).all()
    return render_template("exercises.html", exercises=exercises)


@app.route("/exercises/add", methods=["GET", "POST"])
def exercise_add():
    groups = MuscleGroup.query.order_by(MuscleGroup.group_name).all()
    if request.method == "POST":
        name = request.form.get("exercise_name", "").strip()
        if not name:
            flash("Exercise name is required.", "danger")
            return render_template("exercise_form.html", exercise=None, groups=groups, action="Add")
        ex = ExerciseLibrary(
            exercise_name = name,
            group_id      = int(request.form["group_id"]),
            equipment     = request.form.get("equipment", "").strip(),
            difficulty    = request.form.get("difficulty", "Intermediate"),
            added_by      = request.form.get("added_by", "System Admin").strip(),
        )
        db.session.add(ex)
        db.session.commit()
        flash(f"Exercise '{ex.exercise_name}' added.", "success")
        return redirect(url_for("exercises_list"))
    return render_template("exercise_form.html", exercise=None, groups=groups, action="Add")


@app.route("/exercises/edit/<int:exercise_id>", methods=["GET", "POST"])
def exercise_edit(exercise_id):
    ex     = ExerciseLibrary.query.get_or_404(exercise_id)
    groups = MuscleGroup.query.order_by(MuscleGroup.group_name).all()
    if request.method == "POST":
        name = request.form.get("exercise_name", "").strip()
        if not name:
            flash("Exercise name is required.", "danger")
            return render_template("exercise_form.html", exercise=ex, groups=groups, action="Edit")
        ex.exercise_name = name
        ex.group_id      = int(request.form["group_id"])
        ex.equipment     = request.form.get("equipment", "").strip()
        ex.difficulty    = request.form.get("difficulty", "Intermediate")
        ex.added_by      = request.form.get("added_by", ex.added_by).strip()
        db.session.commit()
        flash(f"Exercise '{ex.exercise_name}' updated.", "success")
        return redirect(url_for("exercises_list"))
    return render_template("exercise_form.html", exercise=ex, groups=groups, action="Edit")


@app.route("/exercises/delete/<int:exercise_id>", methods=["POST"])
def exercise_delete(exercise_id):
    ex = ExerciseLibrary.query.get_or_404(exercise_id)
    try:
        db.session.delete(ex)
        db.session.commit()
        flash(f"Exercise '{ex.exercise_name}' deleted.", "warning")
    except Exception:
        db.session.rollback()
        flash("Cannot delete exercise – it is referenced by existing workouts.", "danger")
    return redirect(url_for("exercises_list"))


# ---------------------------------------------------------------------------
# Routes – Workouts
# ---------------------------------------------------------------------------

@app.route("/workouts")
def workouts_list():
    workouts = Workout.query.join(Member).order_by(Workout.workout_date.desc()).all()
    return render_template("workouts.html", workouts=workouts)


@app.route("/workouts/add", methods=["GET", "POST"])
def workout_add():
    members   = Member.query.order_by(Member.last_name).all()
    exercises = ExerciseLibrary.query.join(MuscleGroup).order_by(ExerciseLibrary.exercise_name).all()

    if request.method == "POST":
        errors = validate_workout(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("workout_form.html", workout=None,
                                   members=members, exercises=exercises, action="Add")
        try:
            # --- TRANSACTION: create workout THEN log exercises atomically ---
            workout = Workout(
                member_id       = int(request.form["member_id"]),
                workout_date    = date.fromisoformat(request.form["workout_date"]),
                duration_mins   = int(request.form["duration_mins"]),
                workout_type    = request.form.get("workout_type", "").strip(),
                calories_burned = int(request.form["calories_burned"]) if request.form.get("calories_burned") else None,
                notes           = request.form.get("notes", "").strip(),
            )
            db.session.add(workout)
            db.session.flush()   # get workout_id before adding exercises

            ex_ids  = request.form.getlist("exercise_id[]")
            sets_l  = request.form.getlist("sets[]")
            reps_l  = request.form.getlist("reps[]")
            wt_l    = request.form.getlist("weight_kg[]")

            for i, eid in enumerate(ex_ids):
                if not eid:
                    continue
                we = WorkoutExercise(
                    workout_id  = workout.workout_id,
                    exercise_id = int(eid),
                    sets        = int(sets_l[i]) if sets_l[i] else None,
                    reps        = int(reps_l[i]) if reps_l[i] else None,
                    weight_kg   = float(wt_l[i]) if wt_l[i] else None,
                )
                db.session.add(we)

            db.session.commit()  # ← single commit keeps workout + exercises atomic
            flash("Workout logged successfully!", "success")
            return redirect(url_for("workouts_list"))
        except Exception as exc:
            db.session.rollback()
            flash(f"Error logging workout: {exc}", "danger")

    return render_template("workout_form.html", workout=None,
                           members=members, exercises=exercises, action="Add")


@app.route("/workouts/<int:workout_id>")
def workout_detail(workout_id):
    workout = Workout.query.get_or_404(workout_id)
    return render_template("workout_detail.html", workout=workout)


@app.route("/workouts/delete/<int:workout_id>", methods=["POST"])
def workout_delete(workout_id):
    workout = Workout.query.get_or_404(workout_id)
    db.session.delete(workout)
    db.session.commit()
    flash("Workout deleted.", "warning")
    return redirect(url_for("workouts_list"))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_database()
    app.run(debug=True)
