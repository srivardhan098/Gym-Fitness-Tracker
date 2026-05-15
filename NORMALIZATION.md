# Normalization Report – GymTrack Database

**CS665 Project 3**  
**Original Schema:** Project 2 (`gym_fitness_tracker.sql`)

---

## 1. Original Schema (Project 2)

```
members         (member_id PK, first_name, last_name, email UNIQUE, phone, date_of_birth, gender, created_at)
memberships     (membership_id PK, member_id FK, plan_type, start_date, end_date, price_paid, status, updated_at)
exercise_library(exercise_id PK, exercise_name, muscle_group, equipment, difficulty, added_by)
workouts        (workout_id PK, member_id FK, workout_date, duration_mins, workout_type, calories_burned, notes)
workout_exercises(we_id PK, workout_id FK, exercise_id FK, sets, reps, weight_kg, logged_at)
```

---

## 2. Original Functional Dependencies

### `members`
- `member_id → first_name, last_name, email, phone, date_of_birth, gender, created_at`
- `email → member_id` (candidate key – email is UNIQUE)

### `memberships`
- `membership_id → member_id, plan_type, start_date, end_date, price_paid, status, updated_at`
- **`plan_type → price_paid`** ← transitive dependency (plan type determines its standard price)

### `exercise_library`
- `exercise_id → exercise_name, muscle_group, equipment, difficulty, added_by`
- **`muscle_group → (set of related exercises)`** ← `muscle_group` is a repeating string value, not normalized

### `workouts`
- `workout_id → member_id, workout_date, duration_mins, workout_type, calories_burned, notes`

### `workout_exercises`
- `we_id → workout_id, exercise_id, sets, reps, weight_kg, logged_at`
- `(workout_id, exercise_id) → sets, reps, weight_kg` (composite natural key)

---

## 3. Anomaly Identification

### `memberships` – Transitive Dependency Anomaly

| Problem | Example |
|---------|---------|
| **Update Anomaly** | If the "Monthly" plan price changes from $49.99 to $54.99, every `memberships` row for Monthly plans must be updated individually. Missed rows cause inconsistency. |
| **Insertion Anomaly** | A new plan type (e.g., "Quarterly") cannot be stored until at least one member purchases it, because `plan_type` and `price_paid` live inside `memberships`. |
| **Deletion Anomaly** | If all members with a "Day Pass" cancel, the fact that a Day Pass plan exists at $14.99 is permanently lost. |

**Root Cause:** `plan_type → price_paid` is a transitive dependency (`membership_id → plan_type → price_paid`), violating 3NF.

### `exercise_library` – Repeating String Anomaly

| Problem | Example |
|---------|---------|
| **Update Anomaly** | Renaming "Chest" to "Pectorals" requires updating every row in `exercise_library` that has `muscle_group = 'Chest'`. |
| **Inconsistency Risk** | Typos like "chest", "Chest", "CHEST" create three different logical groups. |

**Root Cause:** `muscle_group` is a free-text column whose values functionally determine a named category. Extracting it to a lookup table enforces referential integrity and avoids duplication.

---

## 4. Decomposition Steps (Project 2 → 3NF)

### Step 1 – Extract `membership_plans` from `memberships`

**Before:**
```
memberships(membership_id, member_id, plan_type, start_date, end_date, price_paid, status, updated_at)
```

**After:**
```
membership_plans(plan_id PK, plan_type UNIQUE, price, duration_days)
memberships(membership_id PK, member_id FK, plan_id FK, start_date, end_date, price_paid, status, updated_at)
```

- `plan_type` and its canonical `price` now live in one place.
- `price_paid` is kept in `memberships` to record the *actual* price charged (may differ from current plan price due to promotions or historical changes).
- `duration_days` allows automatic `end_date` calculation on the application layer.

### Step 2 – Extract `muscle_groups` from `exercise_library`

**Before:**
```
exercise_library(exercise_id, exercise_name, muscle_group, equipment, difficulty, added_by)
```

**After:**
```
muscle_groups(group_id PK, group_name UNIQUE)
exercise_library(exercise_id PK, exercise_name, group_id FK, equipment, difficulty, added_by)
```

- `muscle_group` string replaced by `group_id` FK.
- Typos and inconsistencies are now impossible; every exercise must reference a valid group.

---

## 5. Final 3NF Relational Schema

```
members (
  member_id       PK  INT AUTO_INCREMENT,
  first_name          VARCHAR(50)  NOT NULL,
  last_name           VARCHAR(50)  NOT NULL,
  email           UNIQUE VARCHAR(100) NOT NULL,
  phone               VARCHAR(20),
  date_of_birth       DATE         NOT NULL,
  gender              VARCHAR(10),
  created_at          DATETIME     DEFAULT NOW()
)

membership_plans (           ← NEW (extracted from memberships)
  plan_id         PK  INT AUTO_INCREMENT,
  plan_type       UNIQUE VARCHAR(30) NOT NULL,
  price               DECIMAL(8,2) NOT NULL,
  duration_days       INT          NOT NULL
)

memberships (
  membership_id   PK  INT AUTO_INCREMENT,
  member_id       FK  → members(member_id)  ON DELETE CASCADE,
  plan_id         FK  → membership_plans(plan_id),
  start_date          DATE         NOT NULL,
  end_date            DATE,
  price_paid          DECIMAL(8,2) NOT NULL,
  status              VARCHAR(20)  DEFAULT 'Active',
  updated_at          DATETIME     DEFAULT NOW()
)

muscle_groups (              ← NEW (extracted from exercise_library)
  group_id        PK  INT AUTO_INCREMENT,
  group_name      UNIQUE VARCHAR(50) NOT NULL
)

exercise_library (
  exercise_id     PK  INT AUTO_INCREMENT,
  exercise_name       VARCHAR(100) NOT NULL,
  group_id        FK  → muscle_groups(group_id),
  equipment           VARCHAR(50),
  difficulty          VARCHAR(20)  DEFAULT 'Intermediate',
  added_by            VARCHAR(50)  DEFAULT 'System Admin'
)

workouts (
  workout_id      PK  INT AUTO_INCREMENT,
  member_id       FK  → members(member_id)  ON DELETE CASCADE,
  workout_date        DATE         NOT NULL,
  duration_mins       INT          NOT NULL,
  workout_type        VARCHAR(50),
  calories_burned     INT,
  notes               TEXT
)

workout_exercises (
  we_id           PK  INT AUTO_INCREMENT,
  workout_id      FK  → workouts(workout_id)           ON DELETE CASCADE,
  exercise_id     FK  → exercise_library(exercise_id)  ON DELETE RESTRICT,
  sets                INT,
  reps                INT,
  weight_kg           DECIMAL(6,2),
  logged_at           DATETIME     DEFAULT NOW()
)
```

### 3NF Verification Checklist

| Table | 1NF | 2NF | 3NF |
|-------|-----|-----|-----|
| members | ✅ Atomic values, PK | ✅ No partial deps | ✅ No transitive deps |
| membership_plans | ✅ | ✅ | ✅ |
| memberships | ✅ | ✅ | ✅ `price_paid` records actual charged amount, not derived |
| muscle_groups | ✅ | ✅ | ✅ |
| exercise_library | ✅ | ✅ | ✅ `group_id` FK replaces text |
| workouts | ✅ | ✅ | ✅ |
| workout_exercises | ✅ | ✅ All non-key attrs depend on full PK | ✅ |

**All tables are in Third Normal Form.**
