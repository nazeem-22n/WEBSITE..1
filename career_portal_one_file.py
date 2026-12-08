import html
import json
import os
import secrets
import sqlite3
from datetime import datetime
from functools import wraps
from io import BytesIO
from pathlib import Path

from flask import (
    Flask, abort, flash, g, get_flashed_messages, redirect, render_template_string, request,
    send_file, session, url_for,
)
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash


ROOT = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", str(ROOT / "career_portal.sqlite3")))
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() == "true",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
)

CAREERS = {
    "Artificial Intelligence": {
        "keywords": "ai artificial intelligence math python programming",
        "skills": "Python, mathematics, statistics and machine learning",
        "courses": "Python, AI fundamentals, machine learning",
        "jobs": "AI engineer, NLP engineer and research assistant",
        "roadmap": ["Computer science and mathematics", "Python programming", "Statistics and linear algebra", "Machine learning", "Build an AI project", "Complete an internship"],
    },
    "Machine Learning": {
        "keywords": "machine learning ml python statistics data math",
        "skills": "Python, statistics, data preparation and model evaluation",
        "courses": "Python, statistics, supervised learning",
        "jobs": "ML engineer, applied scientist and MLOps engineer",
        "roadmap": ["Mathematics and programming", "Python", "Statistics and probability", "Machine-learning algorithms", "Deploy a model", "Complete an internship"],
    },
    "Data Science": {
        "keywords": "data science analytics statistics python sql math",
        "skills": "Python or R, SQL, statistics and data visualization",
        "courses": "Python, SQL, statistics and data visualization",
        "jobs": "Data scientist, data analyst and research analyst",
        "roadmap": ["Mathematics and programming", "Python", "Statistics", "SQL and data preparation", "Build a project portfolio", "Complete an internship"],
    },
    "Software Development": {
        "keywords": "software developer programming coding computer technology python java",
        "skills": "Programming, data structures, debugging and teamwork",
        "courses": "Python or Java, algorithms, Git and software testing",
        "jobs": "Software developer, QA engineer and backend engineer",
        "roadmap": ["Computer science foundations", "Learn Python or Java", "Data structures and algorithms", "Build practical projects", "Complete an internship", "Apply for developer roles"],
    },
    "Cybersecurity": {
        "keywords": "cybersecurity security network ethical hacking computer technology",
        "skills": "Networking, Linux, security analysis and responsible practice",
        "courses": "Networking, Linux, security fundamentals",
        "jobs": "Security analyst, incident responder and security engineer",
        "roadmap": ["Computer and networking foundations", "Linux and operating systems", "Security fundamentals", "Practice in authorized labs", "Earn a relevant certification", "Complete an internship"],
    },
    "Web Development": {
        "keywords": "web frontend javascript design html css development",
        "skills": "HTML, CSS, JavaScript, responsive design and accessibility",
        "courses": "HTML and CSS, JavaScript, React or Flask",
        "jobs": "Frontend developer, full-stack developer and UI engineer",
        "roadmap": ["Web fundamentals", "HTML and CSS", "JavaScript", "Accessible responsive design", "Publish projects", "Complete an internship"],
    },
    "Government Jobs": {
        "keywords": "government public service civil service administration exam",
        "skills": "Communication, reasoning, subject knowledge and consistent study",
        "courses": "Exam syllabus, aptitude, reasoning and current affairs",
        "jobs": "Public administration, civil service and public-sector roles",
        "roadmap": ["Check your degree eligibility", "Choose an official examination", "Study the published syllabus", "Practise aptitude and subject topics", "Apply through the official portal", "Complete selection and training"],
    },
    "Banking": {
        "keywords": "banking finance accounting economics math commerce",
        "skills": "Numeracy, communication, customer service and financial literacy",
        "courses": "Banking, accounting, Excel and financial literacy",
        "jobs": "Banking associate, financial analyst and credit analyst",
        "roadmap": ["Complete a relevant degree", "Build numeracy and communication", "Learn banking fundamentals", "Check official recruitment criteria", "Prepare for the relevant exam", "Apply for graduate roles"],
    },
    "Teaching": {
        "keywords": "teaching education teacher learning communication subject",
        "skills": "Subject knowledge, communication, lesson planning and empathy",
        "courses": "Teaching methods, inclusive education and classroom practice",
        "jobs": "Teacher, tutor, learning designer and education coordinator",
        "roadmap": ["Choose a subject and age group", "Complete subject education", "Check local licensing rules", "Complete accredited teacher training", "Gain classroom experience", "Apply for teaching roles"],
    },
    "Business Management": {
        "keywords": "business management leadership entrepreneurship commerce",
        "skills": "Communication, planning, teamwork and decision-making",
        "courses": "Business fundamentals, project management and marketing",
        "jobs": "Business analyst, project coordinator and operations associate",
        "roadmap": ["Explore business functions", "Build business foundations", "Learn project skills", "Complete practical projects", "Gain internship experience", "Apply for entry-level roles"],
    },
}

BASE = r"""
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }} · CareerCompass</title>
<style>
:root{--ink:#211e46;--purple:#6951e6;--deep:#211d51;--paper:#fff;--bg:#f7f7fc;--line:#e8e6f0}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,sans-serif}
h1,h2,h3{font-family:system-ui,sans-serif;letter-spacing:-.04em}a{color:inherit;text-decoration:none}
header{position:sticky;top:0;z-index:10;display:flex;justify-content:space-between;align-items:center;padding:14px 6%;background:#ffffffed;border-bottom:1px solid var(--line);backdrop-filter:blur(12px)}
.brand{font-weight:850;font-size:18px}.brand b{color:var(--purple)}nav{display:flex;align-items:center;gap:18px}nav a{font-size:13px;font-weight:650}
.button{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 16px;border:0;border-radius:11px;background:linear-gradient(145deg,#795ff0,#5640ce);box-shadow:0 5px 0 #4232a8,0 11px 20px #513dc433;color:white;font-weight:750;cursor:pointer}
.button:active{transform:translateY(3px);box-shadow:0 2px 0 #4232a8}.outline{background:white;color:var(--ink);border:1px solid var(--line);box-shadow:none}
main{max-width:1180px;min-height:70vh;margin:auto;padding:40px 24px 70px}.hero{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:30px;padding:42px 4%}
.hero h1{font-size:clamp(38px,6vw,65px);line-height:1.04}.hero h1 em{color:var(--purple);font-style:normal}.muted{color:#77758d}
.globe{position:relative;width:min(380px,80vw);aspect-ratio:1;margin:auto;perspective:900px;transform-style:preserve-3d}
.orb{position:absolute;inset:23%;border-radius:50%;background:radial-gradient(circle at 30% 25%,#d7f0ff,#55b7e5 25%,#6158d8 63%,#30217d);box-shadow:inset -22px -18px 34px #18135480,0 32px 55px #4c35bb55;animation:spin 14s linear infinite}
.orb:before{content:"";position:absolute;inset:0;border-radius:50%;background:repeating-linear-gradient(90deg,transparent 0 24%,#ffffff38 25%,transparent 26% 49%);animation:spin 9s linear infinite reverse}
.ring{position:absolute;top:39%;left:0;width:100%;height:24%;border:1px solid #927cf1;border-radius:50%;transform:rotateX(68deg);animation:ring 12s linear infinite}
.ring.second{transform:rotateX(68deg) rotateZ(70deg);animation-direction:reverse;animation-duration:16s}
.core{position:absolute;top:40%;left:37%;display:grid;place-content:center;width:26%;height:26%;border:1px solid #ffffffb0;border-radius:22px;background:#ffffffdf;text-align:center;box-shadow:0 14px 30px #29206e55;transform:translateZ(75px);font-size:11px;font-weight:800}
@keyframes spin{to{transform:rotateY(360deg)}}@keyframes ring{to{rotate:360deg}}
.panel,.card{border:1px solid var(--line);border-radius:17px;background:white;padding:22px;box-shadow:0 8px 0 #332b7209,0 17px 35px #2923530b;transition:.25s}
.card:hover{transform:perspective(900px) translateY(-6px) rotateX(3deg);box-shadow:0 18px 36px #29235320}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:15px}.banner{position:relative;display:flex;align-items:center;justify-content:space-between;gap:15px;overflow:hidden;border-radius:20px;padding:25px;background:linear-gradient(115deg,#211d51,#453292);color:white;perspective:1000px}
.banner .globe{position:absolute;right:13%;top:50%;width:210px;opacity:.8;transform:translate(50%,-50%);pointer-events:none}
.banner .orb{inset:26%;animation:spin 18s linear infinite}.banner .ring{animation:ring 9s linear infinite}.banner .core{font-size:8px}
.banner-copy{position:relative;z-index:2;max-width:60%}.student-id{position:relative;z-index:2;padding:12px;border:1px solid #ffffff48;border-radius:12px;background:#ffffff1a}
.sidebar{display:flex;flex-wrap:wrap;gap:8px;margin:17px 0}.sidebar a{padding:8px 11px;border:1px solid var(--line);border-radius:9px;background:white;font-size:12px}
form.stack{display:grid;gap:13px;max-width:600px}.stack label{display:grid;gap:5px;font-size:12px;font-weight:700}
input,select,textarea{width:100%;padding:11px;border:1px solid #dedbe9;border-radius:9px;background:white;font:inherit}textarea{min-height:70px}
.flash{padding:10px 13px;border-radius:9px;background:#f1efff;color:#493caa}
.flow{display:grid;justify-items:center;gap:9px}.step{width:min(650px,100%);padding:15px;border:1px solid var(--line);border-left:4px solid var(--purple);border-radius:12px;background:white;box-shadow:0 6px 16px #211d5110}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}.hint{font-size:12px;color:#77758d}
footer{padding:24px;text-align:center;color:#858198;font-size:12px}
@media(max-width:700px){header{align-items:flex-start;gap:12px}nav{justify-content:flex-end;flex-wrap:wrap;gap:10px}.hero{grid-template-columns:1fr;padding:20px 0}.hero .globe{width:min(300px,75vw)}.banner{min-height:200px}.banner .globe{right:4%;opacity:.48}.banner-copy{max-width:100%}.student-id{align-self:flex-end}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
</style></head><body>
<header><a class="brand" href="{{ url_for('home') }}">Career<b>Compass</b></a>
<nav><a href="{{ url_for('home') }}">Home</a><a href="{{ url_for('careers') }}">Careers</a>
{% if student %}<a href="{{ url_for('dashboard') }}">Dashboard</a><form method="post" action="{{ url_for('logout') }}"><input type="hidden" name="csrf" value="{{ csrf }}"><button class="button outline">Log out</button></form>
{% else %}<a href="{{ url_for('login') }}">Login</a><a class="button" href="{{ url_for('register') }}">Register</a>{% endif %}</nav></header>
<main>{% for message in messages %}<div class="flash">{{ message }}</div>{% endfor %}{{ body }}</main>
<footer>Career Guidance and Information Portal · Your next step starts here</footer>
<script>
document.querySelectorAll("[data-password]").forEach(b=>b.addEventListener("click",()=>{const i=document.querySelector(b.dataset.password);i.type=i.type==="password"?"text":"password";b.textContent=i.type==="password"?"Show":"Hide"}));
let steps=[...document.querySelectorAll(".step")],i=0;function show(n){if(!steps.length)return;i=Math.max(0,Math.min(n,steps.length-1));steps.forEach((s,j)=>s.style.outline=j===i?"2px solid #6951e6":"");let l=document.querySelector("#step-label");if(l)l.textContent=`Step ${i+1} of ${steps.length}`}
document.querySelector("#next")?.addEventListener("click",()=>show(i+1));document.querySelector("#back")?.addEventListener("click",()=>show(i-1));
</script></body></html>
"""


def db():
    if "db" not in g:
        DATABASE.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(str(DATABASE))
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def init_db():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(DATABASE)) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS students(
                student_id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
                mobile TEXT NOT NULL, college TEXT NOT NULL, password_hash TEXT NOT NULL,
                profile_json TEXT NOT NULL DEFAULT '{}', selected_career TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)


@app.teardown_appcontext
def close_db(_error=None):
    connection = g.pop("db", None)
    if connection:
        connection.close()


def safe(value):
    return html.escape(str(value or ""), quote=True)


def token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


@app.before_request
def csrf_check():
    if request.method == "POST":
        supplied = request.form.get("csrf", "")
        expected = session.get("csrf", "")
        if not expected or not secrets.compare_digest(supplied, expected):
            abort(400, "Session expired. Reload the page and try again.")


def page(title, body):
    student = None
    if session.get("student_id"):
        student = db().execute(
            "SELECT student_id,name FROM students WHERE student_id=?",
            (session["student_id"],),
        ).fetchone()
        if student is None:
            session.clear()
    return render_template_string(
        BASE, title=title, body=Markup(body), student=student,
        csrf=token(), messages=get_flashed_messages(),
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        student_id = session.get("student_id")
        student = db().execute("SELECT * FROM students WHERE student_id=?", (student_id,)).fetchone() if student_id else None
        if student is None:
            flash("Please log in to continue.")
            return redirect(url_for("login"))
        g.student = student
        return view(*args, **kwargs)
    return wrapped


def form_token():
    return '<input type="hidden" name="csrf" value="{}">'.format(safe(token()))


@app.route("/")
def home():
    body = """
    <section class="hero"><div><p>YOUR FUTURE, YOUR DIRECTION</p>
    <h1>Discover your future career with <em>smart guidance.</em></h1>
    <p class="muted">Explore your strengths, find career possibilities and build a practical plan for your next step.</p>
    <div class="actions"><a class="button" href="{}">Get started →</a><a class="button outline" href="{}">Student login</a></div>
    </div><div class="globe" aria-label="Animated 3D career globe"><div class="ring"></div><div class="ring second"></div><div class="orb"></div><div class="core">YOUR<br>DIRECTION</div></div></section>
    <section class="grid"><article class="card"><h2>Understand yourself</h2><p>Bring together your studies, strengths, interests and goals.</p></article>
    <article class="card"><h2>Explore careers</h2><p>Compare career options, skills, courses and opportunities.</p></article>
    <article class="card"><h2>Build your roadmap</h2><p>Turn your preferred direction into achievable next steps.</p></article></section>
    """.format(url_for("register"), url_for("login"))
    return page("Home", body)


@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        name, email = request.form.get("name", "").strip(), request.form.get("email", "").strip().lower()
        mobile, college = request.form.get("mobile", "").strip(), request.form.get("college", "").strip()
        password, confirm = request.form.get("password", ""), request.form.get("confirm", "")
        if not name or "@" not in email or len(mobile) < 7 or not college or len(password) < 8:
            error = "Complete every field and use a password with at least 8 characters."
        elif password != confirm:
            error = "Passwords do not match."
        else:
            connection = db()
            try:
                connection.execute("BEGIN IMMEDIATE")
                year = datetime.now().year
                latest = connection.execute(
                    "SELECT student_id FROM students WHERE student_id LIKE ? ORDER BY length(student_id) DESC,student_id DESC LIMIT 1",
                    ("CGP{}%".format(year),),
                ).fetchone()
                sequence = int(latest["student_id"][7:]) + 1 if latest else 1
                student_id = "CGP{}{:03d}".format(year, sequence)
                connection.execute(
                    "INSERT INTO students(student_id,name,email,mobile,college,password_hash,created_at) VALUES(?,?,?,?,?,?,?)",
                    (student_id, name, email, mobile, college,
                     generate_password_hash(password, method="pbkdf2:sha256:600000"),
                     datetime.utcnow().isoformat()),
                )
                connection.commit()
            except sqlite3.IntegrityError:
                connection.rollback()
                error = "That email is already registered."
            if not error:
                body = '<section class="panel"><h1>Welcome, {}!</h1><p>Your Student ID is:</p><h2>{}</h2><p>Save it for login.</p><a class="button" href="{}">Continue to login</a></section>'.format(
                    safe(name), safe(student_id), url_for("login"))
                return page("Registration complete", body)
    body = """
    <section class="panel"><h1>Create your student account</h1><p class="muted">Your Student ID is generated after registration.</p>{}
    <form class="stack" method="post">{}
    <label>Student name<input name="name" required autocomplete="name"></label>
    <label>Email<input type="email" name="email" required autocomplete="email"></label>
    <label>Mobile<input type="tel" name="mobile" required></label>
    <label>College<input name="college" required></label>
    <label>Password<input id="password" type="password" name="password" minlength="8" required><button type="button" data-password="#password">Show</button></label>
    <label>Confirm password<input type="password" name="confirm" minlength="8" required></label>
    <button class="button">Register</button></form></section>
    """.format('<p class="flash">{}</p>'.format(safe(error)) if error else "", form_token())
    return page("Register", body)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip().upper()
        row = db().execute("SELECT * FROM students WHERE student_id=?", (student_id,)).fetchone()
        if row is None or not check_password_hash(row["password_hash"], request.form.get("password", "")):
            error = "Student ID or password is incorrect."
        else:
            session.clear()
            session.permanent = True
            session["student_id"] = row["student_id"]
            token()
            return redirect(url_for("dashboard"))
    body = """
    <section class="panel"><h1>Student login</h1>{}
    <form class="stack" method="post">{}
    <label>Student ID<input name="student_id" placeholder="CGP2026001" required></label>
    <label>Password<input id="login-password" type="password" name="password" required></label>
    <button type="button" data-password="#login-password">Show / hide password</button>
    <button class="button">Log in</button></form><p><a href="{}">Register a new account</a></p></section>
    """.format('<p class="flash">{}</p>'.format(safe(error)) if error else "", form_token(), url_for("register"))
    return page("Login", body)


@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    name = safe(g.student["name"].split()[0])
    selected = safe(g.student["selected_career"])
    body = """
    <section class="banner"><div class="banner-copy"><p>YOUR PERSONAL CAREER SPACE</p>
    <h1>Good to have you here, {}.</h1><p>Your career journey is yours. Let’s find your next step.</p></div>
    <div class="globe" aria-hidden="true"><div class="ring"></div><div class="ring second"></div><div class="orb"></div><div class="core">YOUR<br>NEXT STEP</div></div>
    <div class="student-id">STUDENT ID<br><strong>{}</strong></div></section>
    <nav class="sidebar"><a href="{}">Dashboard</a><a href="{}">My profile</a><a href="{}">Student details</a><a href="{}">Recommendations</a><a href="{}">Career roadmap</a><a href="{}">Career information</a></nav>
    <section class="grid">
      <a class="card" href="{}"><h2>✎ Student details</h2><p>Enter or update your education, skills and interests.</p></a>
      <a class="card" href="{}"><h2>◎ My profile</h2><p>Review all your submitted information.</p></a>
      <a class="card" href="{}"><h2>✦ Recommendations</h2><p>Explore career paths matched to your profile.</p></a>
      <a class="card" href="{}"><h2>↗ {} roadmap</h2><p>Follow your personalized career steps.</p></a>
    </section>
    """.format(name, safe(g.student["student_id"]), url_for("dashboard"),
        url_for("profile"), url_for("details"), url_for("recommendations"),
        url_for("roadmap"), url_for("careers"), url_for("details"),
        url_for("profile"), url_for("recommendations"), url_for("roadmap"),
        selected or "Career")
    return page("Dashboard", body)


FIELDS = [
    ("age", "Age"), ("location", "Location"), ("education", "Current education level"),
    ("course", "Course or stream"), ("tenth", "10th percentage"),
    ("twelfth", "12th or diploma percentage"), ("cgpa", "Current CGPA"),
    ("technical", "Technical skills"), ("nontechnical", "Non-technical skills"),
    ("subjects", "Favourite subjects"), ("interests", "Areas of interest"),
    ("hobbies", "Hobbies"), ("field", "Preferred career field"),
    ("sector", "Government or private sector"), ("higher", "Interested in higher education"),
    ("goal", "Future career goal"),
]


@app.route("/details", methods=["GET", "POST"])
@login_required
def details():
    profile = json.loads(g.student["profile_json"] or "{}")
    error = ""
    if request.method == "POST":
        data = {key: request.form.get(key, "").strip() for key, _label in FIELDS}
        if not data["age"] or not data["course"] or not data["field"] or not data["goal"]:
            error = "Complete age, course, preferred career field and career goal."
        else:
            try:
                age = int(data["age"])
                if not 13 <= age <= 100:
                    raise ValueError
                for key, maximum in (("tenth", 100), ("twelfth", 100), ("cgpa", 10)):
                    if data[key] and not 0 <= float(data[key]) <= maximum:
                        raise ValueError
            except ValueError:
                error = "Check your age and marks. Percentages must be 0–100; CGPA must be 0–10."
        if not error:
            db().execute("UPDATE students SET profile_json=? WHERE student_id=?",
                         (json.dumps(data), g.student["student_id"]))
            db().commit()
            return redirect(url_for("profile"))
        profile = data
    inputs = []
    for key, label in FIELDS:
        value = safe(profile.get(key, ""))
        inputs.append('<label>{}<input name="{}" value="{}" {}></label>'.format(
            safe(label), key, value, "required" if key in ("age", "course", "field", "goal") else ""))
    body = '<section class="panel"><h1>Tell us about yourself</h1><p class="muted">Your profile is shown before career recommendations.</p>{}<form method="post" class="stack">{}</form></section>'.format(
        '<p class="flash">{}</p>'.format(safe(error)) if error else "",
        form_token() + "".join(inputs) + '<button class="button">Save details and view profile</button>')
    return page("Student details", body)


@app.route("/profile")
@login_required
def profile():
    data = json.loads(g.student["profile_json"] or "{}")
    if not data:
        return redirect(url_for("details"))
    rows = "".join("<div><b>{}</b><p>{}</p></div>".format(safe(label), safe(data.get(key, "")) or "Not added")
                   for key, label in FIELDS)
    body = '<section><h1>Your complete student profile</h1><p class="muted">Review your details before continuing to career guidance.</p><div class="grid">{}</div><div class="actions"><a class="button outline" href="{}">Edit details</a><a class="button" href="{}">Continue to career guidance →</a></div></section>'.format(
        rows, url_for("details"), url_for("recommendations"))
    return page("My profile", body)


def matches_for(profile):
    terms = " ".join(str(value) for value in profile.values()).lower()
    scored = []
    for name, info in CAREERS.items():
        hits = sum(1 for word in info["keywords"].split() if word in terms)
        if profile.get("sector", "").lower() == "government" and name in ("Government Jobs", "Banking", "Teaching"):
            hits += 2
        reason = "Matches your stated interests or career goals." if hits else "A related field worth exploring alongside your goals."
        scored.append((hits, name, info, reason))
    return sorted(scored, key=lambda item: (-item[0], item[1]))[:4]


@app.route("/recommendations")
@login_required
def recommendations():
    profile = json.loads(g.student["profile_json"] or "{}")
    if not profile:
        return redirect(url_for("details"))
    cards = []
    for _score, name, info, reason in matches_for(profile):
        cards.append("""
        <article class="card"><h2>{}</h2><p>{}</p><p><b>Why recommended:</b> {}</p>
        <p><b>Skills:</b> {}</p><p><b>Courses:</b> {}</p><p><b>Job opportunities:</b> {}</p>
        <form method="post" action="{}">{}
        <input type="hidden" name="career" value="{}"><button class="button">Choose this career →</button></form></article>
        """.format(safe(name), safe(info["roadmap"][0]), safe(reason), safe(info["skills"]),
                   safe(info["courses"]), safe(info["jobs"]), url_for("select_career"),
                   form_token(), safe(name)))
    body = "<h1>Career recommendations</h1><p class='muted'>Explore these rule-based suggestions. Your profile remains yours to edit.</p><section class='grid'>{}</section>".format("".join(cards))
    return page("Career recommendations", body)


@app.post("/select-career")
@login_required
def select_career():
    career = request.form.get("career", "")
    if career not in CAREERS:
        abort(400, "Choose a listed career.")
    db().execute("UPDATE students SET selected_career=? WHERE student_id=?",
                 (career, g.student["student_id"]))
    db().commit()
    return redirect(url_for("roadmap"))


@app.route("/roadmap")
@login_required
def roadmap():
    career = g.student["selected_career"]
    if career not in CAREERS:
        return redirect(url_for("recommendations"))
    info = CAREERS[career]
    titles = ["Your student profile", "Analyze your education, marks, skills and interests",
              "Recommended courses: " + info["courses"], "Entrance examinations: check official requirements",
              "Higher education and qualifications", "Skill development: " + info["skills"]]
    titles += info["roadmap"]
    titles += ["Internship and practical experience", "Job opportunities: " + info["jobs"],
               "Future career goal: " + career]
    steps = "".join('<div class="step" tabindex="0">{:02d}. {}</div><div class="hint">↓</div>'.format(
        i + 1, safe(title)) for i, title in enumerate(titles))
    body = """
    <h1>Your {} career roadmap</h1><p class="muted">An interactive pathway based on your selected career.</p>
    <div class="actions"><button id="back" class="button outline">← Back</button><button id="next" class="button">Next →</button><span id="step-label"></span><a class="button outline" href="{}">Download PDF</a></div>
    <section class="flow">{}</section>
    """.format(safe(career), url_for("roadmap_pdf"), steps)
    return page("Career roadmap", body)


@app.route("/roadmap.pdf")
@login_required
def roadmap_pdf():
    career = g.student["selected_career"]
    if career not in CAREERS:
        return redirect(url_for("recommendations"))
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    pdf.setTitle("{} career roadmap".format(career))
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(48, 746, "{} Career Roadmap".format(career))
    pdf.setFont("Helvetica", 10)
    y = 714
    for index, step in enumerate(CAREERS[career]["roadmap"], 1):
        pdf.drawString(54, y, "{}. {}".format(index, step[:95]))
        y -= 28
    pdf.save()
    output.seek(0)
    return send_file(output, mimetype="application/pdf", as_attachment=True,
                     download_name="career-roadmap.pdf")


@app.route("/careers")
@login_required
def careers():
    cards = "".join('<article class="card"><h2>{}</h2><p><b>Skills:</b> {}</p><p><b>Courses:</b> {}</p><p><b>Opportunities:</b> {}</p></article>'.format(
        safe(name), safe(info["skills"]), safe(info["courses"]), safe(info["jobs"]))
        for name, info in CAREERS.items())
    return page("Career information", "<h1>Explore career fields</h1><section class='grid'>{}</section>".format(cards))


@app.errorhandler(400)
def bad_request(error):
    return page("Request error", '<section class="panel"><h1>Please try again</h1><p>{}</p><a class="button" href="{}">Home</a></section>'.format(
        safe(error.description), url_for("home"))), 400


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
