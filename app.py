from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection
from functools import wraps

app = Flask(__name__)

# Change this to a secure random secret before deployment.
app.secret_key = "change-this-to-a-random-secret-key"


# ==========================================
# LOGIN REQUIRED DECORATOR
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        connection = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT user_id, full_name, email, password
                FROM app_users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            cursor.close()

            if user and check_password_hash(
                user["password"], password
            ):

                session["user_id"] = user["user_id"]
                session["full_name"] = user["full_name"]

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "danger")

        except Exception as e:
            print("Login Error:", e)
            flash("Something went wrong. Please try again.", "danger")

        finally:
            if connection and not connection.closed:
                connection.close()

    return render_template("login.html")


# ==========================================
# SIGNUP
# ==========================================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        full_name = request.form["full_name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not full_name or not email or not password:
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        connection = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO app_users
                (full_name, email, password)
                VALUES (%s, %s, %s)
                """,
                (full_name, email, hashed_password)
            )

            connection.commit()
            cursor.close()

            flash(
                "Account created successfully. Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except Exception as e:

            if connection and not connection.closed:
                connection.rollback()

            print("Registration Error:", e)

            flash(
                "Registration failed. This email may already exist.",
                "danger"
            )

        finally:
            if connection and not connection.closed:
                connection.close()

    return render_template("signup.html")


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        user_id = session["user_id"]

        # TOTAL ORGANIZATIONS

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM organizations
            WHERE created_by = %s
            """,
            (user_id,)
        )

        total_organizations = cursor.fetchone()["total"]

        # TOTAL ASSESSMENTS

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM assessments
            WHERE user_id = %s
            """,
            (user_id,)
        )

        total_assessments = cursor.fetchone()["total"]

        # READINESS DISTRIBUTION

        cursor.execute(
            """
            SELECT

                COUNT(*) FILTER (
                    WHERE readiness_percentage >= 80
                ) AS good,

                COUNT(*) FILTER (
                    WHERE readiness_percentage >= 60
                    AND readiness_percentage < 80
                ) AS moderate,

                COUNT(*) FILTER (
                    WHERE readiness_percentage >= 40
                    AND readiness_percentage < 60
                ) AS needs_improvement,

                COUNT(*) FILTER (
                    WHERE readiness_percentage < 40
                ) AS critical

            FROM assessments

            WHERE user_id = %s
            """,
            (user_id,)
        )

        readiness_distribution = cursor.fetchone()

        good_assessments = readiness_distribution["good"]

        critical_assessments = readiness_distribution["critical"]

        # RECENT ASSESSMENTS

        cursor.execute(
            """
            SELECT
                a.assessment_id,
                a.readiness_percentage,
                a.risk_level,
                a.assessment_date,
                o.organization_name

            FROM assessments a

            JOIN organizations o
                ON a.organization_id = o.organization_id

            WHERE a.user_id = %s

            ORDER BY a.assessment_date DESC

            LIMIT 5
            """,
            (user_id,)
        )

        recent_assessments = cursor.fetchall()

        cursor.close()

        return render_template(
            "dashboard.html",

            total_organizations=total_organizations,

            total_assessments=total_assessments,

            good_assessments=good_assessments,

            critical_assessments=critical_assessments,

            readiness_distribution=readiness_distribution,

            recent_assessments=recent_assessments
        )

    except Exception as e:

        print("Dashboard Error:", e)

        flash(
            "Unable to load dashboard. Please try again.",
            "danger"
        )

        return redirect(url_for("login"))

    finally:
        if connection and not connection.closed:
            connection.close()


# ==========================================
# ORGANIZATION MANAGEMENT
# ==========================================

@app.route("/organization", methods=["GET", "POST"])
@login_required
def organization():

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # ADD ORGANIZATION

        if request.method == "POST":

            name = request.form["organization_name"].strip()

            industry = request.form["industry"].strip()

            address = request.form.get("address", "").strip()

            email = request.form.get("contact_email", "").strip()

            if not name or not industry:
                flash(
                    "Organization name and industry are required.",
                    "danger"
                )

                return redirect(url_for("organization"))

            cursor.execute(
                """
                INSERT INTO organizations
                (
                    organization_name,
                    industry,
                    address,
                    contact_email,
                    created_by
                )

                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    name,
                    industry,
                    address,
                    email,
                    session["user_id"]
                )
            )

            connection.commit()

            flash(
                "Organization added successfully!",
                "success"
            )

            return redirect(url_for("organization"))

        # FETCH ORGANIZATIONS

        cursor.execute(
            """
            SELECT *
            FROM organizations

            WHERE created_by = %s

            ORDER BY created_at DESC
            """,
            (session["user_id"],)
        )

        organizations = cursor.fetchall()

        cursor.close()

        return render_template(
            "organization.html",
            organizations=organizations
        )

    except Exception as e:

        if connection and not connection.closed:
            connection.rollback()

        print("Organization Error:", e)

        flash(
            "Unable to process organization request.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    finally:
        if connection and not connection.closed:
            connection.close()


# ==========================================
# ASSESSMENT
# ==========================================

ASSESSMENT_QUESTIONS = [
    ("Backup", "Are critical data and systems backed up regularly?"),
    ("Backup", "Are backups stored offsite or in the cloud?"),
    ("Backup", "Are backups tested for successful restoration?"),
    ("Plan", "Is there a documented disaster recovery plan?"),
    ("Plan", "Is the plan reviewed and updated at least yearly?"),
    ("Plan", "Are recovery time (RTO) and recovery point (RPO) objectives defined?"),
    ("Infrastructure", "Is there a secondary site or failover environment?"),
    ("Infrastructure", "Is there backup power (UPS or generator) for critical systems?"),
    ("People", "Are staff trained on disaster recovery procedures?"),
    ("People", "Are roles and emergency contacts clearly assigned?"),
]

ANSWER_POINTS = {"yes": 2, "partial": 1, "no": 0}


def get_risk_level(percentage):
    if percentage >= 80:
        return "Low"
    if percentage >= 60:
        return "Moderate"
    if percentage >= 40:
        return "High"
    return "Critical"


@app.route("/assessment", methods=["GET", "POST"])
@login_required
def assessment():

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT organization_id, organization_name
            FROM organizations
            WHERE created_by = %s
            ORDER BY organization_name
            """,
            (session["user_id"],)
        )
        organizations = cursor.fetchall()

        if request.method == "POST":

            organization_id = request.form.get("organization_id")

            valid_ids = {str(o["organization_id"]) for o in organizations}

            if organization_id not in valid_ids:
                flash("Please select a valid organization.", "danger")
                return redirect(url_for("assessment"))

            total = 0
            answers = []

            for i in range(len(ASSESSMENT_QUESTIONS)):
                answer = request.form.get(f"q{i}")

                if answer not in ANSWER_POINTS:
                    flash("Please answer every question.", "danger")
                    return redirect(url_for("assessment"))

                total += ANSWER_POINTS[answer]
                answers.append((i, answer))

            max_score = len(ASSESSMENT_QUESTIONS) * 2
            percentage = round((total / max_score) * 100, 2)
            risk_level = get_risk_level(percentage)

            cursor.execute(
                """
                INSERT INTO assessments
                (user_id, organization_id, readiness_percentage,
                 risk_level, assessment_date)
                VALUES (%s, %s, %s, %s, NOW())
                RETURNING assessment_id
                """,
                (session["user_id"], organization_id,
                 percentage, risk_level)
            )

            new_id = cursor.fetchone()["assessment_id"]

            for question_index, answer in answers:
                cursor.execute(
                    """
                    INSERT INTO assessment_answers
                    (assessment_id, question_index, answer)
                    VALUES (%s, %s, %s)
                    """,
                    (new_id, question_index, answer)
                )

            connection.commit()

            flash("Assessment completed successfully.", "success")

            return redirect(url_for("results", assessment_id=new_id))

        cursor.close()

        return render_template(
            "assessment.html",
            organizations=organizations,
            questions=ASSESSMENT_QUESTIONS
        )

    except Exception as e:

        if connection and not connection.closed:
            connection.rollback()

        print("Assessment Error:", e)

        flash("Unable to process assessment.", "danger")

        return redirect(url_for("dashboard"))

    finally:
        if connection and not connection.closed:
            connection.close()


# ==========================================
# RESULTS (single assessment)
# ==========================================

@app.template_filter("risk_badge")
def risk_badge(risk_level):
    return {
        "Low": "success",
        "Moderate": "info",
        "High": "warning",
        "Critical": "danger",
    }.get(risk_level, "secondary")


@app.route("/results/<int:assessment_id>")
@login_required
def results(assessment_id):

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                a.assessment_id,
                a.readiness_percentage,
                a.risk_level,
                a.assessment_date,
                o.organization_name,
                o.industry

            FROM assessments a

            JOIN organizations o
                ON a.organization_id = o.organization_id

            WHERE a.assessment_id = %s
              AND a.user_id = %s
            """,
            (assessment_id, session["user_id"])
        )

        assessment_row = cursor.fetchone()

        if not assessment_row:
            flash("Assessment not found.", "danger")
            return redirect(url_for("report"))

        cursor.execute(
            """
            SELECT question_index, answer
            FROM assessment_answers
            WHERE assessment_id = %s
            ORDER BY question_index
            """,
            (assessment_id,)
        )

        saved_answers = cursor.fetchall()

        cursor.close()

        categories = {}
        gaps = []

        for row in saved_answers:
            index = row["question_index"]

            if index >= len(ASSESSMENT_QUESTIONS):
                continue

            category, question = ASSESSMENT_QUESTIONS[index]
            points = ANSWER_POINTS.get(row["answer"], 0)

            entry = categories.setdefault(
                category, {"points": 0, "max": 0}
            )
            entry["points"] += points
            entry["max"] += 2

            if row["answer"] != "yes":
                gaps.append({
                    "category": category,
                    "question": question,
                    "answer": row["answer"],
                })

        for entry in categories.values():
            entry["percentage"] = round(
                entry["points"] / entry["max"] * 100
            )

        return render_template(
            "results.html",
            assessment=assessment_row,
            categories=categories,
            gaps=gaps,
            has_details=bool(saved_answers)
        )

    except Exception as e:

        print("Results Error:", e)

        flash("Unable to load results.", "danger")

        return redirect(url_for("dashboard"))

    finally:
        if connection and not connection.closed:
            connection.close()


# ==========================================
# REPORT (all assessments)
# ==========================================

@app.route("/report")
@login_required
def report():

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        user_id = session["user_id"]

        organization_filter = request.args.get("organization_id", "")

        cursor.execute(
            """
            SELECT organization_id, organization_name
            FROM organizations
            WHERE created_by = %s
            ORDER BY organization_name
            """,
            (user_id,)
        )

        organizations = cursor.fetchall()

        query = """
            SELECT
                a.assessment_id,
                a.readiness_percentage,
                a.risk_level,
                a.assessment_date,
                o.organization_name,
                o.industry

            FROM assessments a

            JOIN organizations o
                ON a.organization_id = o.organization_id

            WHERE a.user_id = %s
        """

        params = [user_id]

        if organization_filter.isdigit():
            query += " AND a.organization_id = %s"
            params.append(int(organization_filter))

        query += " ORDER BY a.assessment_date DESC"

        cursor.execute(query, params)

        assessments = cursor.fetchall()

        cursor.close()

        scores = [float(a["readiness_percentage"]) for a in assessments]

        summary = {
            "count": len(scores),
            "average": round(sum(scores) / len(scores), 1) if scores else 0,
            "highest": max(scores) if scores else 0,
            "lowest": min(scores) if scores else 0,
        }

        return render_template(
            "report.html",
            assessments=assessments,
            organizations=organizations,
            selected_organization=organization_filter,
            summary=summary
        )

    except Exception as e:

        print("Report Error:", e)

        flash("Unable to load report.", "danger")

        return redirect(url_for("dashboard"))

    finally:
        if connection and not connection.closed:
            connection.close()


# ==========================================
# RISK ANALYSIS
# ==========================================

@app.route("/risk-analysis")
@login_required
def risk_analysis():

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        user_id = session["user_id"]

        # Latest assessment for each organization

        cursor.execute(
            """
            SELECT DISTINCT ON (a.organization_id)
                a.assessment_id,
                a.readiness_percentage,
                a.risk_level,
                a.assessment_date,
                o.organization_name

            FROM assessments a

            JOIN organizations o
                ON a.organization_id = o.organization_id

            WHERE a.user_id = %s

            ORDER BY a.organization_id, a.assessment_date DESC
            """,
            (user_id,)
        )

        latest = cursor.fetchall()

        at_risk = sorted(
            [r for r in latest if r["risk_level"] in ("High", "Critical")],
            key=lambda r: float(r["readiness_percentage"])
        )

        # Answers across all of this user's assessments

        cursor.execute(
            """
            SELECT aa.question_index, aa.answer, COUNT(*) AS total

            FROM assessment_answers aa

            JOIN assessments a
                ON aa.assessment_id = a.assessment_id

            WHERE a.user_id = %s

            GROUP BY aa.question_index, aa.answer
            """,
            (user_id,)
        )

        rows = cursor.fetchall()

        cursor.close()

        question_stats = {}

        for row in rows:
            index = row["question_index"]

            if index >= len(ASSESSMENT_QUESTIONS):
                continue

            stat = question_stats.setdefault(
                index, {"yes": 0, "partial": 0, "no": 0}
            )
            stat[row["answer"]] = row["total"]

        categories = {}
        weak_questions = []

        for index, stat in question_stats.items():
            category, question = ASSESSMENT_QUESTIONS[index]

            answered = stat["yes"] + stat["partial"] + stat["no"]
            points = stat["yes"] * 2 + stat["partial"]

            entry = categories.setdefault(
                category, {"points": 0, "max": 0}
            )
            entry["points"] += points
            entry["max"] += answered * 2

            gaps = stat["partial"] + stat["no"]

            if gaps:
                weak_questions.append({
                    "category": category,
                    "question": question,
                    "no": stat["no"],
                    "partial": stat["partial"],
                    "score": points / (answered * 2) * 100,
                })

        for entry in categories.values():
            entry["percentage"] = round(
                entry["points"] / entry["max"] * 100
            )

        categories = dict(
            sorted(categories.items(), key=lambda c: c[1]["percentage"])
        )

        weak_questions.sort(key=lambda q: q["score"])

        return render_template(
            "risk_analysis.html",
            at_risk=at_risk,
            categories=categories,
            weak_questions=weak_questions[:5],
            has_data=bool(rows)
        )

    except Exception as e:

        print("Risk Analysis Error:", e)

        flash("Unable to load risk analysis.", "danger")

        return redirect(url_for("dashboard"))

    finally:
        if connection and not connection.closed:
            connection.close()


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("login"))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )