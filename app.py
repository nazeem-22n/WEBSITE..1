import os
import secrets
import sqlite3
import hashlib
import smtplib
import ssl
from datetime import datetime, timedelta
from email.message import EmailMessage
from functools import wraps
from io import BytesIO
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    make_response,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "data" / "career_portal.db")))

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() == "true",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
)


CAREERS = {
    "artificial-intelligence": {
        "name": "Artificial Intelligence",
        "icon": "✦",
        "description": "Build systems that can understand language, recognize patterns and make useful decisions.",
        "keywords": ["artificial intelligence", "ai", "machine learning", "technology", "math", "mathematics", "python"],
        "qualification": "A degree in computer science, AI, data science, mathematics or a related field.",
        "skills": "Python, linear algebra, statistics, problem-solving and machine-learning fundamentals.",
        "courses": ["Python programming", "AI fundamentals", "Machine learning", "Deep learning"],
        "exams": "Entrance requirements vary by institution; check each university's official admissions page.",
        "higher_education": "MSc in Artificial Intelligence, machine learning or computer science.",
        "jobs": "AI engineer, research assistant, NLP engineer and computer-vision developer.",
        "growth": "Progress into specialist engineering, applied research or AI product leadership.",
        "roadmap": ["Computer science and mathematics foundations", "Python programming", "Statistics and linear algebra", "Machine learning foundations", "Deep learning and responsible AI", "Build an AI project portfolio", "AI internship or research project"],
    },
    "machine-learning": {
        "name": "Machine Learning",
        "icon": "◉",
        "description": "Use data and algorithms to build software that improves through experience.",
        "keywords": ["machine learning", "ml", "artificial intelligence", "python", "math", "mathematics", "statistics"],
        "qualification": "A degree in computer science, statistics, data science, mathematics or a related subject.",
        "skills": "Python, statistics, data preparation, model evaluation and clear communication.",
        "courses": ["Python for data analysis", "Statistics", "Supervised learning", "MLOps"],
        "exams": "Check the admissions criteria for the relevant undergraduate or postgraduate program.",
        "higher_education": "MSc in machine learning, AI, statistics or data science.",
        "jobs": "Machine-learning engineer, applied scientist and ML operations engineer.",
        "growth": "Grow into senior ML engineering, applied science or technical leadership.",
        "roadmap": ["Mathematics and programming foundations", "Python", "Probability and statistics", "SQL and data preparation", "Machine-learning algorithms", "Model evaluation and deployment", "Projects and internship"],
    },
    "data-science": {
        "name": "Data Science",
        "icon": "▥",
        "description": "Turn complex datasets into evidence, predictions and decisions people can act on.",
        "keywords": ["data science", "data", "statistics", "math", "mathematics", "python", "analytics", "analysis"],
        "qualification": "A degree in data science, statistics, mathematics, computer science, economics or a related discipline.",
        "skills": "Python or R, SQL, statistics, data visualization and critical thinking.",
        "courses": ["Python and pandas", "Statistics for data science", "SQL", "Data visualization"],
        "exams": "University entrance requirements differ; confirm prerequisites with each institution.",
        "higher_education": "MSc in data science, analytics, statistics or applied mathematics.",
        "jobs": "Data scientist, data analyst, research analyst and decision scientist.",
        "growth": "Advance into senior data science, analytics management or specialist research.",
        "roadmap": ["Mathematics and programming foundations", "Python", "Statistics and probability", "SQL and data wrangling", "Machine learning", "Create a data portfolio", "Analytics internship"],
    },
    "software-development": {
        "name": "Software Development",
        "icon": "⌘",
        "description": "Plan, build, test and maintain the software that powers everyday services.",
        "keywords": ["software", "developer", "programming", "coding", "computer science", "technology", "python", "java"],
        "qualification": "A degree or diploma in computer science, software engineering, IT or a demonstrable equivalent portfolio.",
        "skills": "One programming language, data structures, debugging, version control and teamwork.",
        "courses": ["Python or Java", "Data structures and algorithms", "Git and GitHub", "Software testing"],
        "exams": "University-specific entrance examinations and prerequisites apply.",
        "higher_education": "BSc or MSc in computer science, software engineering or IT.",
        "jobs": "Software developer, QA engineer, backend engineer and application developer.",
        "growth": "Progress to senior engineer, architect, engineering manager or independent product builder.",
        "roadmap": ["Computer science foundations", "Learn Python or Java", "Data structures and algorithms", "Git and software testing", "Build practical projects", "Complete an internship", "Apply for software developer roles"],
    },
    "cybersecurity": {
        "name": "Cybersecurity",
        "icon": "⬡",
        "description": "Help organizations protect systems, information and people from digital threats.",
        "keywords": ["cybersecurity", "security", "network", "computer science", "technology", "ethical hacking"],
        "qualification": "A degree or diploma in cybersecurity, computer science, IT or networking.",
        "skills": "Networking, operating systems, security analysis, scripting and responsible practice.",
        "courses": ["Networking fundamentals", "Linux", "Security foundations", "Incident response"],
        "exams": "Use official university admissions information; professional certification prerequisites vary.",
        "higher_education": "Advanced study in information security, digital forensics or computer science.",
        "jobs": "Security analyst, incident responder, security engineer and digital-forensics associate.",
        "growth": "Specialize in cloud security, incident response, architecture or security leadership.",
        "roadmap": ["Computer and networking foundations", "Linux and operating systems", "Networking and security basics", "Learn safe scripting", "Practice in authorized labs", "Earn an entry-level certification", "Security internship"],
    },
    "web-development": {
        "name": "Web Development",
        "icon": "◎",
        "description": "Create accessible, attractive websites and web applications for real users.",
        "keywords": ["web development", "web", "frontend", "front-end", "javascript", "design", "html", "css"],
        "qualification": "A degree, diploma or portfolio in computer science, web development, design or a related area.",
        "skills": "HTML, CSS, JavaScript, responsive design, accessibility and version control.",
        "courses": ["HTML and CSS", "JavaScript", "Responsive design", "React or Flask"],
        "exams": "Entry requirements depend on the college or university course selected.",
        "higher_education": "Further study in computer science, interaction design or software engineering.",
        "jobs": "Frontend developer, full-stack developer, UI engineer and web designer.",
        "growth": "Grow into full-stack, accessibility, UX engineering or technical leadership.",
        "roadmap": ["Digital and web fundamentals", "HTML and CSS", "JavaScript", "Responsive and accessible design", "Build and publish websites", "Complete client or team projects", "Web development internship"],
    },
    "government-jobs": {
        "name": "Government Jobs",
        "icon": "▤",
        "description": "Explore public-service careers and prepare for relevant government recruitment examinations.",
        "keywords": ["government", "public service", "civil service", "public sector", "exam", "administration"],
        "qualification": "Eligibility is role-specific; many officer examinations require a recognized bachelor's degree.",
        "skills": "Consistent study habits, communication, reasoning and subject knowledge relevant to the examination.",
        "courses": ["Exam-specific syllabus preparation", "Aptitude and reasoning", "Writing and current affairs"],
        "exams": "Review official recruitment notices for current eligibility, dates and examination stages.",
        "higher_education": "Consider postgraduate study relevant to the target public-service role.",
        "jobs": "Public administration, civil service, policy, public-sector and government department roles.",
        "growth": "Career progression depends on service rules, examinations, experience and the employing department.",
        "roadmap": ["Review your degree and eligibility", "Choose a specific government examination", "Download its official syllabus", "Prepare aptitude and subject topics", "Take practice examinations", "Apply through the official recruitment portal", "Complete selection and training"],
    },
    "banking": {
        "name": "Banking",
        "icon": "▰",
        "description": "Work in financial services, supporting customers, institutions and responsible lending.",
        "keywords": ["banking", "finance", "accounting", "economics", "math", "mathematics", "commerce"],
        "qualification": "A bachelor's degree is commonly required for graduate roles; requirements vary by employer.",
        "skills": "Numeracy, communication, financial literacy, customer service and attention to detail.",
        "courses": ["Financial accounting", "Banking fundamentals", "Excel and data analysis", "Customer service"],
        "exams": "Check current official bank recruitment notices for examination and eligibility details.",
        "higher_education": "MBA in finance, MSc in finance or a relevant professional qualification.",
        "jobs": "Banking associate, financial analyst, relationship manager and credit analyst.",
        "growth": "Develop into specialist finance, risk management, branch leadership or banking operations.",
        "roadmap": ["Build a relevant degree", "Strengthen numeracy and communication", "Learn financial and banking fundamentals", "Check official recruitment eligibility", "Prepare for the relevant exam", "Apply for graduate banking roles", "Develop on-the-job financial expertise"],
    },
    "teaching": {
        "name": "Teaching",
        "icon": "▧",
        "description": "Support learners by explaining ideas, designing lessons and building inclusive classrooms.",
        "keywords": ["teaching", "education", "teacher", "learning", "communication", "subject"],
        "qualification": "A relevant subject qualification and the teaching credential required by your local education authority.",
        "skills": "Subject expertise, clear communication, lesson planning, empathy and classroom management.",
        "courses": ["Subject-specific study", "Teaching methods", "Inclusive education", "Classroom practice"],
        "exams": "Teacher eligibility and licensing examinations vary by country and education level.",
        "higher_education": "Teacher education, subject specialization or a master's in education.",
        "jobs": "School teacher, tutor, learning designer and education program coordinator.",
        "growth": "Advance to subject specialist, department lead, education leadership or curriculum design.",
        "roadmap": ["Choose the age group and subject", "Complete relevant subject education", "Check local teacher licensing rules", "Complete accredited teacher training", "Gain supervised classroom experience", "Apply to schools or education programs", "Continue professional development"],
    },
    "business-management": {
        "name": "Business Management",
        "icon": "▦",
        "description": "Help organizations set priorities, serve customers and deliver projects effectively.",
        "keywords": ["business", "management", "leadership", "entrepreneurship", "communication", "commerce"],
        "qualification": "A bachelor's degree in business, management, commerce or a field relevant to the sector.",
        "skills": "Communication, planning, teamwork, financial awareness and evidence-based decision-making.",
        "courses": ["Business fundamentals", "Project management", "Marketing", "Financial literacy"],
        "exams": "Business-school entrance requirements differ; confirm details on each school's official website.",
        "higher_education": "MBA or postgraduate study in management, entrepreneurship or a chosen business function.",
        "jobs": "Business analyst, project coordinator, operations associate and marketing executive.",
        "growth": "Build experience and specialize into leadership, product, operations or entrepreneurship.",
        "roadmap": ["Explore business functions", "Build a foundation in business and commerce", "Learn project and communication skills", "Gain practical experience through projects", "Complete a business internship", "Apply for entry-level roles", "Grow into a specialist or team leader"],
    },
}


ROADMAP_STAGES = [
    ("Student registration", "person-plus"),
    ("Student login", "key"),
    ("Personal dashboard", "grid"),
    ("Enter educational details", "edit"),
    ("Submit student information", "check"),
    ("Display complete student profile", "user"),
    ("Analyze academic performance", "chart"),
    ("Analyze skills and interests", "spark"),
    ("Generate career recommendations", "lightbulb"),
    ("Select preferred career", "target"),
]


def get_db():
    if "db" not in g:
        DATABASE.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(str(DATABASE))
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def init_db():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DATABASE))
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mobile TEXT NOT NULL,
            college_name TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS student_credentials (
            student_id TEXT PRIMARY KEY REFERENCES students(student_id) ON DELETE CASCADE,
            password_hash TEXT NOT NULL,
            session_version INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS educational_details (
            student_id TEXT PRIMARY KEY REFERENCES students(student_id) ON DELETE CASCADE,
            age INTEGER NOT NULL,
            location TEXT NOT NULL,
            education_level TEXT NOT NULL,
            course_stream TEXT NOT NULL,
            tenth_percentage REAL,
            twelfth_percentage REAL,
            current_cgpa REAL,
            career_field TEXT NOT NULL,
            sector_preference TEXT NOT NULL,
            higher_education TEXT NOT NULL,
            career_goal TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS skills_interests (
            student_id TEXT PRIMARY KEY REFERENCES students(student_id) ON DELETE CASCADE,
            technical_skills TEXT NOT NULL,
            non_technical_skills TEXT NOT NULL,
            favourite_subjects TEXT NOT NULL,
            areas_of_interest TEXT NOT NULL,
            hobbies TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS career_recommendations (
            student_id TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
            career_slug TEXT NOT NULL,
            score INTEGER NOT NULL,
            reason TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            PRIMARY KEY (student_id, career_slug)
        );
        CREATE TABLE IF NOT EXISTS selected_career_paths (
            student_id TEXT PRIMARY KEY REFERENCES students(student_id) ON DELETE CASCADE,
            career_slug TEXT NOT NULL,
            selected_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            token_hash TEXT PRIMARY KEY,
            student_id TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
            expires_at TEXT NOT NULL,
            used_at TEXT
        );
        """
    )
    connection.commit()
    connection.close()


@app.teardown_appcontext
def close_db(_error=None):
    database = g.pop("db", None)
    if database is not None:
        database.close()


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@app.context_processor
def inject_template_helpers():
    return {"csrf_token": csrf_token, "current_year": datetime.now().year}


@app.before_request
def protect_post_requests():
    if request.method == "POST":
        supplied = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not expected or not secrets.compare_digest(supplied, expected):
            abort(400, description="Your session token is missing or expired. Refresh the page and try again.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("student_id"):
            flash("Please log in to access your student dashboard.", "info")
            return redirect(url_for("login", next=request.path))
        student = get_db().execute(
            """
            SELECT s.student_id, s.name, s.email, s.mobile, s.college_name,
                   c.session_version
            FROM students s JOIN student_credentials c ON c.student_id = s.student_id
            WHERE s.student_id = ?
            """,
            (session["student_id"],),
        ).fetchone()
        if student is None or session.get("session_version") != student["session_version"]:
            session.clear()
            return redirect(url_for("login"))
        g.student = student
        return view(*args, **kwargs)

    return wrapped


def profile_for(student_id):
    return get_db().execute(
        """
        SELECT s.student_id, s.name, s.email, s.mobile, s.college_name, s.created_at,
               e.age, e.location, e.education_level, e.course_stream,
               e.tenth_percentage, e.twelfth_percentage, e.current_cgpa,
               e.career_field, e.sector_preference, e.higher_education, e.career_goal,
               e.updated_at,
               i.technical_skills, i.non_technical_skills, i.favourite_subjects,
               i.areas_of_interest, i.hobbies
        FROM students s
        LEFT JOIN educational_details e ON e.student_id = s.student_id
        LEFT JOIN skills_interests i ON i.student_id = s.student_id
        WHERE s.student_id = ?
        """,
        (student_id,),
    ).fetchone()


def split_items(value):
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def recommendations_for(profile):
    terms = []
    for field in ("career_field", "course_stream", "technical_skills", "non_technical_skills",
                  "favourite_subjects", "areas_of_interest", "hobbies", "career_goal"):
        terms.extend(split_items(profile[field]))
    normalized_terms = [term.casefold() for term in terms]
    results = []
    for slug, career in CAREERS.items():
        hits = [word for word in career["keywords"] if any(word in term for term in normalized_terms)]
        score = len(set(hits))
        marks = [profile[field] for field in ("tenth_percentage", "twelfth_percentage") if profile[field] is not None]
        if profile["current_cgpa"] is not None and profile["current_cgpa"] >= 8:
            score += 1
        if any(mark >= 80 for mark in marks) and slug in ("data-science", "machine-learning", "artificial-intelligence"):
            score += 1
        if profile["sector_preference"].casefold() == "government" and slug in ("government-jobs", "banking", "teaching"):
            score += 2
        if profile["higher_education"].casefold() == "yes" and slug in (
            "data-science", "machine-learning", "artificial-intelligence", "software-development"
        ):
            score += 1
        why = []
        if hits:
            unique_hits = list(dict.fromkeys(hits))
            why.append("matches your interests or experience in " + ", ".join(unique_hits[:3]))
        if any(mark >= 80 for mark in marks) and slug in (
            "data-science", "machine-learning", "artificial-intelligence"
        ):
            why.append("your academic results support a quantitative learning pathway")
        if profile["sector_preference"].casefold() == "government" and slug in (
            "government-jobs", "banking", "teaching"
        ):
            why.append("fits your government-sector preference")
        if profile["higher_education"].casefold() == "yes" and slug in (
            "data-science", "machine-learning", "artificial-intelligence", "software-development"
        ):
            why.append("offers clear opportunities for further study")
        results.append({
            "slug": slug,
            "career": career,
            "score": score,
            "reason": "; ".join(why) + "." if why else "a broad pathway worth exploring alongside your stated career goal.",
        })
    results.sort(key=lambda result: (-result["score"], result["career"]["name"]))
    return results[:4]


def details_form_data():
    return {
        "name": request.form.get("name", "").strip(),
        "email": request.form.get("email", "").strip().lower(),
        "age": request.form.get("age", "").strip(),
        "location": request.form.get("location", "").strip(),
        "education_level": request.form.get("education_level", "").strip(),
        "course_stream": request.form.get("course_stream", "").strip(),
        "college_name": request.form.get("college_name", "").strip(),
        "tenth_percentage": request.form.get("tenth_percentage", "").strip(),
        "twelfth_percentage": request.form.get("twelfth_percentage", "").strip(),
        "current_cgpa": request.form.get("current_cgpa", "").strip(),
        "technical_skills": request.form.get("technical_skills", "").strip(),
        "non_technical_skills": request.form.get("non_technical_skills", "").strip(),
        "favourite_subjects": request.form.get("favourite_subjects", "").strip(),
        "areas_of_interest": request.form.get("areas_of_interest", "").strip(),
        "hobbies": request.form.get("hobbies", "").strip(),
        "career_field": request.form.get("career_field", "").strip(),
        "sector_preference": request.form.get("sector_preference", "").strip(),
        "higher_education": request.form.get("higher_education", "").strip(),
        "career_goal": request.form.get("career_goal", "").strip(),
    }


def parse_optional_number(value, label, maximum):
    if not value:
        return None
    try:
        number = float(value)
    except ValueError:
        raise ValueError("{} must be a number.".format(label))
    if number < 0 or number > maximum:
        raise ValueError("{} must be between 0 and {}.".format(label, maximum))
    return number


@app.route("/")
def home():
    return render_template("home.html", careers=list(CAREERS.items())[:6])


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        mobile = request.form.get("mobile", "").strip()
        college = request.form.get("college_name", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        errors = []
        if len(name) < 2:
            errors.append("Enter your full name.")
        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            errors.append("Enter a valid email address.")
        if not mobile or len(mobile) < 7 or len(mobile) > 20:
            errors.append("Enter a valid mobile number.")
        if not college:
            errors.append("Enter your college name.")
        if len(password) < 8:
            errors.append("Choose a password with at least 8 characters.")
        if password != confirm:
            errors.append("The passwords do not match.")
        if errors:
            return render_template("register.html", errors=errors, values=request.form), 400
        database = get_db()
        try:
            database.execute("BEGIN IMMEDIATE")
            year = datetime.now().year
            latest = database.execute(
                """
                SELECT student_id FROM students WHERE student_id LIKE ?
                ORDER BY length(student_id) DESC, student_id DESC LIMIT 1
                """,
                ("CGP{}%".format(year),),
            ).fetchone()
            sequence = int(latest["student_id"][7:]) + 1 if latest else 1
            student_id = "CGP{}{:03d}".format(year, sequence)
            database.execute(
                "INSERT INTO students (student_id, name, email, mobile, college_name, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (student_id, name, email, mobile, college, datetime.utcnow().isoformat()),
            )
            database.execute(
                "INSERT INTO student_credentials (student_id, password_hash) VALUES (?, ?)",
                (student_id, generate_password_hash(password, method="pbkdf2:sha256:600000")),
            )
            database.commit()
        except sqlite3.IntegrityError:
            database.rollback()
            return render_template(
                "register.html",
                errors=["That email address is already registered. Try logging in instead."],
                values=request.form,
            ), 409
        except Exception:
            database.rollback()
            raise
        return render_template("registration_success.html", student_id=student_id, name=name)
    return render_template("register.html", errors=[], values={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip().upper()
        password = request.form.get("password", "")
        row = get_db().execute(
            """
            SELECT s.student_id, c.password_hash, c.session_version
            FROM students s JOIN student_credentials c ON c.student_id = s.student_id
            WHERE s.student_id = ?
            """,
            (student_id,),
        ).fetchone()
        if row is None or not check_password_hash(row["password_hash"], password):
            return render_template(
                "login.html",
                error="The Student ID or password is incorrect.",
                student_id=student_id,
            ), 401
        session.clear()
        session.permanent = True
        session["student_id"] = row["student_id"]
        session["session_version"] = row["session_version"]
        csrf_token()
        next_path = request.args.get("next", "")
        if next_path.startswith("/") and not next_path.startswith("//"):
            return redirect(next_path)
        return redirect(url_for("dashboard"))
    return render_template("login.html", error=None, student_id=request.args.get("student_id", ""))


def send_password_reset_email(email, reset_url):
    host = os.environ.get("SMTP_HOST")
    if not host:
        return False
    sender = os.environ.get("EMAIL_FROM", os.environ.get("SMTP_USERNAME", ""))
    if not sender:
        app.logger.error("Set EMAIL_FROM or SMTP_USERNAME before enabling password reset emails")
        return False
    message = EmailMessage()
    message["Subject"] = "Reset your CareerCompass password"
    message["From"] = sender
    message["To"] = email
    message.set_content(
        "We received a request to reset your CareerCompass password.\n\n"
        "Use this one-time link within 30 minutes:\n{}\n\n"
        "If you did not request this, you can ignore this email.".format(reset_url)
    )
    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            smtp.ehlo()
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
            username = os.environ.get("SMTP_USERNAME")
            if username:
                smtp.login(username, os.environ.get("SMTP_PASSWORD", ""))
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, ValueError):
        app.logger.exception("Unable to deliver a student password reset email")
        return False
    return True


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip().upper()
        email = request.form.get("email", "").strip().lower()
        student = get_db().execute(
            "SELECT student_id, email FROM students WHERE student_id = ? AND email = ?",
            (student_id, email),
        ).fetchone()
        if student:
            raw_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
            expires = (datetime.utcnow().replace(microsecond=0) + timedelta(minutes=30)).isoformat()
            get_db().execute(
                "INSERT INTO password_reset_tokens (token_hash, student_id, expires_at, used_at) VALUES (?, ?, ?, NULL)",
                (token_hash, student["student_id"], expires),
            )
            get_db().commit()
            public_base_url = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
            reset_url = public_base_url + url_for("reset_password", token=raw_token)
            if not public_base_url.startswith(("https://", "http://")):
                reset_url = ""
            if not reset_url or not send_password_reset_email(student["email"], reset_url):
                get_db().execute(
                    "DELETE FROM password_reset_tokens WHERE token_hash = ?",
                    (token_hash,),
                )
                get_db().commit()
        flash(
            "If those details match an account and email delivery is configured, a one-time reset link will be sent. "
            "If you do not receive one, contact your college portal administrator.",
            "info",
        )
        return redirect(url_for("forgot_password"))
    return render_template("forgot_password.html")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    reset = get_db().execute(
        "SELECT student_id FROM password_reset_tokens WHERE token_hash = ? AND used_at IS NULL AND expires_at > ?",
        (token_hash, datetime.utcnow().replace(microsecond=0).isoformat()),
    ).fetchone()
    if reset is None:
        abort(400, description="This password reset link is invalid or has expired. Request a new one.")
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        errors = []
        if len(password) < 8:
            errors.append("Choose a password with at least 8 characters.")
        if password != confirm:
            errors.append("The passwords do not match.")
        if errors:
            return render_template("reset_password.html", token=token, errors=errors), 400
        database = get_db()
        database.execute(
            "UPDATE student_credentials SET password_hash = ?, session_version = session_version + 1 WHERE student_id = ?",
            (generate_password_hash(password, method="pbkdf2:sha256:600000"), reset["student_id"]),
        )
        database.execute(
            "DELETE FROM password_reset_tokens WHERE student_id = ?",
            (reset["student_id"],),
        )
        database.commit()
        flash("Your password has been updated. Log in with your Student ID and new password.", "success")
        return redirect(url_for("login"))
    return render_template("reset_password.html", token=token, errors=[])


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been securely logged out.", "success")
    return redirect(url_for("home"))


@app.post("/delete-account")
@login_required
def delete_account():
    confirmation = request.form.get("confirmation", "")
    password = request.form.get("password", "")
    if confirmation != "DELETE":
        flash("Type DELETE to confirm account removal.", "info")
        return redirect(url_for("profile"))
    credential = get_db().execute(
        "SELECT password_hash FROM student_credentials WHERE student_id = ?",
        (g.student["student_id"],),
    ).fetchone()
    if credential is None or not check_password_hash(credential["password_hash"], password):
        flash("Your password was incorrect. No account data was deleted.", "info")
        return redirect(url_for("profile"))
    database = get_db()
    database.execute("DELETE FROM students WHERE student_id = ?", (g.student["student_id"],))
    database.commit()
    session.clear()
    flash("Your account and associated student information have been deleted.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    profile = profile_for(g.student["student_id"])
    selected = get_db().execute(
        "SELECT career_slug FROM selected_career_paths WHERE student_id = ?",
        (g.student["student_id"],),
    ).fetchone()
    recommendation_count = get_db().execute(
        "SELECT COUNT(*) AS count FROM career_recommendations WHERE student_id = ?",
        (g.student["student_id"],),
    ).fetchone()["count"]
    return render_template(
        "dashboard.html",
        profile=profile,
        selected=CAREERS.get(selected["career_slug"]) if selected else None,
        recommendation_count=recommendation_count,
    )


@app.route("/details", methods=["GET", "POST"])
@login_required
def details():
    student_id = g.student["student_id"]
    existing = profile_for(student_id)
    if request.method == "POST":
        data = details_form_data()
        required = (
            "name", "email", "age", "location", "education_level", "course_stream",
            "college_name", "career_field", "sector_preference", "higher_education", "career_goal",
        )
        errors = ["Complete the required fields: {}.".format(", ".join(
            field.replace("_", " ") for field in required if not data[field]
        ))] if any(not data[field] for field in required) else []
        if "@" not in data["email"]:
            errors.append("Enter a valid email address.")
        try:
            age = int(data["age"])
            if age < 13 or age > 100:
                errors.append("Age must be between 13 and 100.")
            tenth = parse_optional_number(data["tenth_percentage"], "10th percentage", 100)
            twelfth = parse_optional_number(data["twelfth_percentage"], "12th or diploma percentage", 100)
            cgpa = parse_optional_number(data["current_cgpa"], "Current CGPA", 10)
        except ValueError as error:
            errors.append(str(error))
            age, tenth, twelfth, cgpa = 0, None, None, None
        if errors:
            return render_template("details.html", profile=data, errors=errors), 400
        database = get_db()
        try:
            database.execute("BEGIN IMMEDIATE")
            database.execute(
                "UPDATE students SET name = ?, email = ?, college_name = ? WHERE student_id = ?",
                (data["name"], data["email"], data["college_name"], student_id),
            )
            database.execute(
                """
                INSERT INTO educational_details
                (student_id, age, location, education_level, course_stream, tenth_percentage,
                 twelfth_percentage, current_cgpa, career_field, sector_preference,
                 higher_education, career_goal, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    age=excluded.age, location=excluded.location, education_level=excluded.education_level,
                    course_stream=excluded.course_stream, tenth_percentage=excluded.tenth_percentage,
                    twelfth_percentage=excluded.twelfth_percentage, current_cgpa=excluded.current_cgpa,
                    career_field=excluded.career_field, sector_preference=excluded.sector_preference,
                    higher_education=excluded.higher_education, career_goal=excluded.career_goal,
                    updated_at=excluded.updated_at
                """,
                (student_id, age, data["location"], data["education_level"], data["course_stream"],
                 tenth, twelfth, cgpa, data["career_field"], data["sector_preference"],
                 data["higher_education"], data["career_goal"], datetime.utcnow().isoformat()),
            )
            database.execute(
                """
                INSERT INTO skills_interests
                (student_id, technical_skills, non_technical_skills, favourite_subjects, areas_of_interest, hobbies)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    technical_skills=excluded.technical_skills,
                    non_technical_skills=excluded.non_technical_skills,
                    favourite_subjects=excluded.favourite_subjects,
                    areas_of_interest=excluded.areas_of_interest,
                    hobbies=excluded.hobbies
                """,
                (student_id, data["technical_skills"], data["non_technical_skills"],
                 data["favourite_subjects"], data["areas_of_interest"], data["hobbies"]),
            )
            database.execute("DELETE FROM career_recommendations WHERE student_id = ?", (student_id,))
            database.execute("DELETE FROM selected_career_paths WHERE student_id = ?", (student_id,))
            database.commit()
        except sqlite3.IntegrityError as error:
            database.rollback()
            if "students.email" in str(error):
                return render_template(
                    "details.html", profile=data,
                    errors=["That email address belongs to another account."],
                ), 409
            raise
        except Exception:
            database.rollback()
            raise
        return redirect(url_for("profile"))
    return render_template("details.html", profile=existing, errors=[])


@app.route("/profile")
@login_required
def profile():
    details = profile_for(g.student["student_id"])
    if not details or not details["age"]:
        flash("Complete your student details to see your full profile summary.", "info")
        return redirect(url_for("details"))
    return render_template("profile.html", profile=details)


@app.route("/recommendations")
@login_required
def recommendations():
    details = profile_for(g.student["student_id"])
    if not details or not details["age"]:
        flash("Complete your student details before exploring personalized careers.", "info")
        return redirect(url_for("details"))
    results = recommendations_for(details)
    database = get_db()
    now = datetime.utcnow().isoformat()
    database.execute("DELETE FROM career_recommendations WHERE student_id = ?", (g.student["student_id"],))
    for result in results:
        database.execute(
            "INSERT INTO career_recommendations (student_id, career_slug, score, reason, generated_at) VALUES (?, ?, ?, ?, ?)",
            (g.student["student_id"], result["slug"], result["score"], result["reason"], now),
        )
    database.commit()
    return render_template("recommendations.html", results=results, profile=details)


@app.post("/select-career")
@login_required
def select_career():
    career_slug = request.form.get("career_slug", "")
    owned_recommendation = get_db().execute(
        "SELECT career_slug FROM career_recommendations WHERE student_id = ? AND career_slug = ?",
        (g.student["student_id"], career_slug),
    ).fetchone()
    if owned_recommendation is None:
        abort(400, description="Choose a career from your own recommendations.")
    get_db().execute(
        """
        INSERT INTO selected_career_paths (student_id, career_slug, selected_at)
        VALUES (?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET career_slug=excluded.career_slug, selected_at=excluded.selected_at
        """,
        (g.student["student_id"], career_slug, datetime.utcnow().isoformat()),
    )
    get_db().commit()
    return redirect(url_for("flowchart"))


def selected_career(student_id):
    row = get_db().execute(
        "SELECT career_slug FROM selected_career_paths WHERE student_id = ?",
        (student_id,),
    ).fetchone()
    if row is None or row["career_slug"] not in CAREERS:
        return None
    return row["career_slug"]


def flowchart_nodes(student_id):
    slug = selected_career(student_id)
    if not slug:
        return None, None
    career = CAREERS[slug]
    nodes = [{"title": title, "kind": "start" if index == 0 else "account", "icon": "✦" if index == 0 else "✓"} for index, (title, _icon) in enumerate(ROADMAP_STAGES)]
    nodes.extend(
        [
            {"title": "Identify required qualifications", "kind": "learn", "icon": "◇"},
            {"title": career["roadmap"][0], "kind": "learn", "icon": "◎"},
        ]
    )
    for index, title in enumerate(career["roadmap"][1:]):
        nodes.append({"title": title, "kind": "build" if index < len(career["roadmap"]) - 3 else "launch", "icon": "↗"})
    nodes.extend([
        {"title": "Recommend courses: " + ", ".join(career["courses"][:3]), "kind": "learn", "icon": "▤"},
        {"title": "Entrance examinations: " + career["exams"], "kind": "learn", "icon": "✎"},
        {"title": "Higher education: " + career["higher_education"], "kind": "learn", "icon": "⌂"},
        {"title": "Skill development: " + career["skills"], "kind": "build", "icon": "✦"},
        {"title": "Internship and practical experience", "kind": "build", "icon": "⚙"},
        {"title": "Job opportunities: " + career["jobs"], "kind": "launch", "icon": "↗"},
        {"title": "Future career goal: " + career["name"] + " · " + career["growth"], "kind": "finish", "icon": "★"},
    ])
    return slug, nodes


@app.route("/flowchart")
@login_required
def flowchart():
    slug, nodes = flowchart_nodes(g.student["student_id"])
    if not slug:
        flash("Choose a recommended career to create your personalized roadmap.", "info")
        return redirect(url_for("recommendations"))
    return render_template("flowchart.html", career=CAREERS[slug], nodes=nodes)


@app.route("/flowchart.pdf")
@login_required
def flowchart_pdf():
    slug, nodes = flowchart_nodes(g.student["student_id"])
    if not slug:
        abort(404, description="Choose a career before downloading a roadmap.")
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.pdfgen import canvas
    output = BytesIO()
    page_width, page_height = landscape(letter)
    pdf = canvas.Canvas(output, pagesize=(page_width, page_height))
    pdf.setTitle("{} career roadmap".format(CAREERS[slug]["name"]))
    per_page = 8
    for start in range(0, len(nodes), per_page):
        page_nodes = nodes[start:start + per_page]
        pdf.setFillColor(colors.HexColor("#17143b"))
        pdf.setFont("Helvetica-Bold", 17)
        pdf.drawString(40, page_height - 40, "{} career roadmap".format(CAREERS[slug]["name"]))
        pdf.setFont("Helvetica", 9)
        pdf.setFillColor(colors.HexColor("#67708a"))
        pdf.drawString(40, page_height - 57, "Personalized for {} · {}".format(g.student["name"], g.student["student_id"]))
        box_height = 54
        gap = 12
        y = page_height - 83
        for index, node in enumerate(page_nodes):
            current_y = y - box_height
            color = {
                "start": "#6d55e8", "account": "#5268d8", "learn": "#3884ce",
                "build": "#7955ca", "launch": "#df8a3c", "finish": "#258b71",
            }.get(node["kind"], "#5268d8")
            pdf.setFillColor(colors.HexColor(color))
            pdf.roundRect(44, current_y, page_width - 88, box_height, 10, fill=1, stroke=0)
            pdf.setFillColor(colors.white)
            pdf.setFont("Helvetica", 9)
            text = node["title"]
            max_chars = 115
            lines = [text[i:i + max_chars] for i in range(0, len(text), max_chars)] or [""]
            for line_index, line in enumerate(lines[:3]):
                pdf.drawString(58, current_y + box_height - 19 - line_index * 12, "{}. {}".format(start + index + 1, line))
            if index < len(page_nodes) - 1:
                center_x = page_width / 2
                arrow_y = current_y - gap + 3
                pdf.setStrokeColor(colors.HexColor("#9a92ce"))
                pdf.setLineWidth(1)
                pdf.line(center_x, current_y - 2, center_x, arrow_y)
                pdf.line(center_x, arrow_y, center_x - 3, arrow_y + 4)
                pdf.line(center_x, arrow_y, center_x + 3, arrow_y + 4)
            y = current_y - gap
        pdf.setFont("Helvetica", 8)
        pdf.setFillColor(colors.HexColor("#67708a"))
        pdf.drawRightString(page_width - 40, 24, "Page {}".format(start // per_page + 1))
        pdf.showPage()
    pdf.save()
    output.seek(0)
    response = make_response(send_file(
        output,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="{}-career-roadmap.pdf".format(slug),
    ))
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/careers")
@login_required
def careers():
    return render_template("careers.html", careers=CAREERS)


@app.route("/careers/<career_slug>")
@login_required
def career_detail(career_slug):
    career = CAREERS.get(career_slug)
    if career is None:
        abort(404)
    return render_template("career_detail.html", career=career, career_slug=career_slug)


@app.route("/resources")
@login_required
def resources():
    return render_template("resources.html")


@app.errorhandler(400)
@app.errorhandler(404)
def handle_client_error(error):
    return render_template("error.html", error=error), error.code


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
