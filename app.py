import os
import math
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from db import query_db, execute_db, init_db

app = Flask(__name__)
app.config.from_object(Config)

# Custom Template Filters
@app.template_filter('cos_approx')
def cos_approx_filter(deg):
    try:
        return round(math.cos(math.radians(float(deg))), 4)
    except Exception:
        return 0.0

@app.template_filter('sin_approx')
def sin_approx_filter(deg):
    try:
        return round(math.sin(math.radians(float(deg))), 4)
    except Exception:
        return 0.0

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Helper function to check login requirement
def login_required(role=None):
    def decorator(f):
        def wrapped(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                flash('Access denied: Unauthorized role privilege.', 'danger')
                return redirect(url_for('index'))
            
            # Automatically track and update student streak on activity
            if session.get('role') == 'student':
                update_student_streak(session['user_id'])
                evaluate_and_award_badges(session['user_id'])
                
            return f(*args, **kwargs)
        wrapped.__name__ = f.__name__
        return wrapped
    return decorator

# ----------------------------------------------------
# FEATURE 3: LEARNING STREAK HELPER
# ----------------------------------------------------
def update_student_streak(student_id):
    today = date.today()
    streak = query_db("SELECT * FROM STREAK WHERE student_id = %s", [student_id], one=True)
    
    if not streak:
        execute_db("""
            INSERT INTO STREAK (student_id, current_streak, max_streak, last_active_date)
            VALUES (%s, 1, 1, %s)
        """, [student_id, str(today)])
        session['streak'] = 1
        return
        
    last_date_str = str(streak['last_active_date'])[:10]
    try:
        last_date = datetime.strptime(last_date_str, '%Y-%m-%d').date()
    except Exception:
        last_date = today
        
    diff = (today - last_date).days
    
    if diff == 1:
        new_curr = streak['current_streak'] + 1
        new_max = max(streak['max_streak'], new_curr)
        execute_db("""
            UPDATE STREAK SET current_streak = %s, max_streak = %s, last_active_date = %s
            WHERE student_id = %s
        """, [new_curr, new_max, str(today), student_id])
        session['streak'] = new_curr
    elif diff > 1:
        execute_db("""
            UPDATE STREAK SET current_streak = 1, last_active_date = %s
            WHERE student_id = %s
        """, [str(today), student_id])
        session['streak'] = 1
    else:
        session['streak'] = streak['current_streak']

# ----------------------------------------------------
# FEATURE 4: BADGES & ACHIEVEMENTS ENGINE HELPER
# ----------------------------------------------------
def evaluate_and_award_badges(student_id):
    # 1. Welcome badge
    award_badge_by_criteria(student_id, 'welcome')
    
    # 2. Check 7-day streak
    streak = query_db("SELECT * FROM STREAK WHERE student_id = %s", [student_id], one=True)
    if streak and streak['current_streak'] >= 7:
        award_badge_by_criteria(student_id, 'streak_7')
        
    # 3. Check 2+ course enrollments
    enroll_cnt = query_db("SELECT COUNT(*) as cnt FROM ENROLLMENT WHERE student_id = %s", [student_id], one=True)['cnt']
    if enroll_cnt >= 2:
        award_badge_by_criteria(student_id, 'enroll_2')
        
    # 4. Check 100% course completion
    comp_cnt = query_db("SELECT COUNT(*) as cnt FROM ENROLLMENT WHERE student_id = %s AND completion_percentage >= 100", [student_id], one=True)['cnt']
    if comp_cnt >= 1:
        award_badge_by_criteria(student_id, 'course_100')
        
    # 5. Check 100% quiz score
    perf_cnt = query_db("SELECT COUNT(*) as cnt FROM RESULT WHERE student_id = %s AND percentage >= 100", [student_id], one=True)['cnt']
    if perf_cnt >= 1:
        award_badge_by_criteria(student_id, 'quiz_100')

def award_badge_by_criteria(student_id, criteria):
    badge = query_db("SELECT * FROM BADGE WHERE criteria_type = %s", [criteria], one=True)
    if badge:
        already_earned = query_db("SELECT 1 FROM STUDENT_BADGE WHERE student_id = %s AND badge_id = %s",
                                  [student_id, badge['badge_id']], one=True)
        if not already_earned:
            execute_db("INSERT INTO STUDENT_BADGE (student_id, badge_id) VALUES (%s, %s)", 
                       [student_id, badge['badge_id']])

# ----------------------------------------------------
# FEATURE 1: WEAK TOPIC DETECTOR HELPER
# ----------------------------------------------------
def get_student_weak_topics(student_id):
    # Retrieve question topics where score performance is low
    results = query_db("""
        SELECT r.*, q.quiz_name, c.course_name, c.course_id
        FROM RESULT r
        JOIN QUIZ q ON r.quiz_id = q.quiz_id
        JOIN COURSE c ON q.course_id = c.course_id
        WHERE r.student_id = %s
    """, [student_id])
    
    topic_stats = {}
    for r in results:
        questions = query_db("SELECT * FROM QUESTION WHERE quiz_id = %s", [r['quiz_id']])
        for q in questions:
            t = q.get('topic') or 'General DBMS'
            if t not in topic_stats:
                topic_stats[t] = {'total': 0, 'low_attempts': 0}
            topic_stats[t]['total'] += 1
            if r['percentage'] < 70:
                topic_stats[t]['low_attempts'] += 1
                
    weak_topics = []
    for t, data in topic_stats.items():
        if data['low_attempts'] > 0:
            pct = round((data['low_attempts'] / data['total']) * 100, 1)
            weak_topics.append({
                'topic': t,
                'fail_rate': pct,
                'recommendation': f"Review study materials and retake practice exercises in {t}."
            })
            
    # Default sample weak topic if new student has low scores or needs guidance
    if not weak_topics and results:
        for r in results:
            if r['percentage'] < 70:
                weak_topics.append({
                    'topic': 'SQL Joins & Normalization',
                    'fail_rate': 40.0,
                    'recommendation': 'Review ER Diagrams and 3NF/BCNF normalization rules.'
                })
                break
                
    return weak_topics

# Initialize DB on start if empty
@app.before_request
def setup_initial_db():
    if not hasattr(app, '_db_initialized'):
        try:
            query_db("SELECT 1 FROM STUDENT LIMIT 1")
        except Exception:
            init_db()
        app._db_initialized = True

# ----------------------------------------------------
# PUBLIC ROUTES & API
# ----------------------------------------------------
# PUBLIC ROUTES & API
# ----------------------------------------------------
@app.route('/')
def index():
    courses = query_db("""
        SELECT c.*, i.name as instructor_name,
               (SELECT COUNT(*) FROM ENROLLMENT e WHERE e.course_id = c.course_id) as enrolled_count
        FROM COURSE c
        JOIN INSTRUCTOR i ON c.instructor_id = i.instructor_id
        ORDER BY c.course_id DESC LIMIT 6
    """)
    
    stats = {
        'students': query_db("SELECT COUNT(*) as cnt FROM STUDENT", one=True)['cnt'],
        'instructors': query_db("SELECT COUNT(*) as cnt FROM INSTRUCTOR", one=True)['cnt'],
        'courses': query_db("SELECT COUNT(*) as cnt FROM COURSE", one=True)['cnt'],
        'enrollments': query_db("SELECT COUNT(*) as cnt FROM ENROLLMENT", one=True)['cnt'],
    }

    # Student Personalization Hub Data
    student_profile = None
    if session.get('user_id') and session.get('role') == 'student':
        sid = session['user_id']
        streak = query_db("SELECT * FROM STREAK WHERE student_id = %s", [sid], one=True) or {'current_streak': 1, 'max_streak': 1}
        earned_badges = query_db("""
            SELECT b.*, sb.earned_at
            FROM STUDENT_BADGE sb
            JOIN BADGE b ON sb.badge_id = b.badge_id
            WHERE sb.student_id = %s
            ORDER BY sb.earned_at DESC
        """, [sid])
        enrolled_courses = query_db("""
            SELECT c.*, i.name as instructor_name, e.enrollment_date, e.completion_percentage
            FROM ENROLLMENT e
            JOIN COURSE c ON e.course_id = c.course_id
            JOIN INSTRUCTOR i ON c.instructor_id = i.instructor_id
            WHERE e.student_id = %s
            ORDER BY e.enrollment_id DESC LIMIT 3
        """, [sid])
        weak_topics = get_student_weak_topics(sid)
        
        # Calculate greeting based on local time
        current_hour = datetime.now().hour
        if current_hour < 12:
            time_greeting = "Good morning"
        elif current_hour < 17:
            time_greeting = "Good afternoon"
        else:
            time_greeting = "Good evening"

        # Calculate student DNA Score
        avg_score = query_db("SELECT AVG(percentage) as avg FROM RESULT WHERE student_id = %s", [sid], one=True)['avg'] or 0
        dna_score = int((avg_score * 0.5) + (min(100, streak['current_streak'] * 10) * 0.3) + (len(earned_badges) * 5))
        dna_score = min(100, max(10, dna_score))

        student_profile = {
            'greeting': time_greeting,
            'streak': streak,
            'badges': earned_badges,
            'badge_count': len(earned_badges),
            'enrolled_courses': enrolled_courses,
            'enrolled_count': len(enrolled_courses),
            'weak_topics': weak_topics,
            'dna_score': dna_score,
            'top_weak_topic': weak_topics[0]['topic'] if weak_topics else None
        }
    
    return render_template('index.html', courses=courses, stats=stats, student_profile=student_profile)

@app.route('/api/stats')
def api_stats():
    return jsonify({
        'students': query_db("SELECT COUNT(*) as cnt FROM STUDENT", one=True)['cnt'],
        'instructors': query_db("SELECT COUNT(*) as cnt FROM INSTRUCTOR", one=True)['cnt'],
        'courses': query_db("SELECT COUNT(*) as cnt FROM COURSE", one=True)['cnt'],
        'enrollments': query_db("SELECT COUNT(*) as cnt FROM ENROLLMENT", one=True)['cnt'],
    })

# ----------------------------------------------------
# FEATURE 2: INTELLIGENT COMPANION ("Pulse") API
# ----------------------------------------------------
@app.route('/api/chatbot', methods=['POST'])
def api_chatbot():
    data = request.get_json() or {}
    raw_message = data.get('message', '').strip()
    message = raw_message.lower()
    personality = data.get('personality', 'mentor').lower() # mentor, celebration, focus, friend

    # Contextual personalization for logged-in students
    student_name = session.get('name')
    user_id = session.get('user_id')
    role = session.get('role')
    
    student_ctx = ""
    weak_topic_name = "Normalization & SQL Joins"
    streak_days = 1
    if role == 'student' and user_id:
        streak_info = query_db("SELECT current_streak FROM STREAK WHERE student_id = %s", [user_id], one=True)
        streak_days = streak_info['current_streak'] if streak_info else 1
        weak_list = get_student_weak_topics(user_id)
        if weak_list:
            weak_topic_name = weak_list[0]['topic']
        student_ctx = f" (Student: {student_name} | Streak: {streak_days} 🔥)"

    # Character identity & self-introduction
    if 'who are you' in message or 'what are you' in message or 'pulse' in message and ('you' in message or 'name' in message):
        reply = (
            "🤖 **Hey! I'm Pulse!** Your futuristic student companion on SynaptoPulse! 🎧🎒\n\n"
            "I rock neon headphones, carry a tiny backpack full of DBMS cheat sheets, and change expressions based on how you study! "
            "You can switch my personality anytime:\n"
            "• 🧠 **Mentor Mode**: Calm & encouraging conceptual guide\n"
            "• 🎉 **Celebration Mode**: High-energy hype for streaks & badges\n"
            "• 🎯 **Focus Mode**: Minimal, laser-focused study answers\n"
            "• 😂 **Friend Mode**: Casual banter & study buddy humor"
        )

    # 1. Interactive Practice & Quiz Me Mode
    elif 'quiz me' in message or 'practice question' in message or 'test me' in message:
        if personality == 'celebration':
            intro = "🎉 **BOOM! CHALLENGE ACCEPTED! Let's score some XP!** 🚀\n\n"
        elif personality == 'focus':
            intro = "🎯 **Quick Check:**\n\n"
        elif personality == 'friend':
            intro = "Alright buddy, let's see what you've got! Don't let me down 😂:\n\n"
        else:
            intro = "🧠 **PulseBot Practice Challenge:** Let's test your understanding step-by-step:\n\n"

        reply = (
            f"{intro}"
            "**Question:** In relational database design, which Normal Form guarantees that EVERY non-prime attribute is fully functionally dependent on the ENTIRE candidate key (no partial dependencies)?\n\n"
            "• **A)** 1NF\n"
            "• **B)** 2NF\n"
            "• **C)** 3NF\n"
            "• **D)** BCNF\n\n"
            "💡 *Tip: Reply with 'The answer is B' or ask me to break it down!*"
        )
    elif 'answer is b' in message or 'it is b' in message or message == 'b':
        if personality == 'celebration':
            reply = "🎉 **BOOM! ABSOLUTELY SPOT ON!** 🚀 2NF removes partial dependencies completely! Take +50 virtual XP! You're on fire today! 🔥"
        elif personality == 'friend':
            reply = "Ayeee nailed it! 😎 2NF eliminates partial dependencies where an attribute depends only on part of a composite key. High five! ✋"
        elif personality == 'focus':
            reply = "🎯 **Correct (2NF)**. Eliminates partial dependency: non-prime attributes must depend on the whole candidate key."
        else:
            reply = "🎯 **Bingo! Correct!** 2NF removes partial dependencies where a non-prime attribute depends only on a subset of a composite primary key. Excellent DBMS comprehension! 🚀"
    elif message in ['a', 'c', 'd', 'it is a', 'it is c', 'it is d']:
        if personality == 'friend':
            reply = "Oof, not quite friend! 😂 The correct answer is **B (2NF)**. 1NF is atomic values, 2NF kills partial dependencies, and 3NF tackles transitive ones!"
        elif personality == 'focus':
            reply = "❌ Incorrect. Correct answer: **B (2NF)**. Partial dependencies are removed in 2NF."
        else:
            reply = "❌ Not quite! The correct answer is **B (2NF)**. 1NF removes repeating groups, 2NF removes partial dependencies, and 3NF removes transitive dependencies!"

    # 2. Database Normalization (1NF, 2NF, 3NF, BCNF)
    elif 'bcnf' in message:
        if personality == 'friend':
            reply = (
                "📐 **Boyce-Codd Normal Form (BCNF) in simple terms:**\n\n"
                "Look, 3NF was cool, but BCNF is the strict teacher of normalization 😂! "
                "The golden rule: for *any* functional dependency `X -> Y`, **X MUST be a super key**. Period!\n\n"
                "• If it's in BCNF, you automatically get 3NF, 2NF, and 1NF for free!"
            )
        elif personality == 'focus':
            reply = (
                "🎯 **BCNF Definition:**\n"
                "• Strict condition: In `X -> Y`, `X` must be a super key.\n"
                "• Removes all functional dependency anomalies.\n"
                "• Stricter than 3NF."
            )
        else:
            reply = (
                "📐 **Boyce-Codd Normal Form (BCNF):**\n\n"
                "A relation is in **BCNF** if for every functional dependency `X -> Y`, **X must be a super key**.\n\n"
                "• BCNF is stricter than 3NF and eliminates all anomalies arising from functional dependencies.\n"
                "• If a relation is in BCNF, it is automatically in 3NF, 2NF, and 1NF."
            )
    elif 'normal' in message or '1nf' in message or '2nf' in message or '3nf' in message:
        if personality == 'friend':
            reply = (
                "📊 **Normalization Ladder (No Boring Jargon Edition 😂):**\n\n"
                "1. **1NF:** Stop cramming multiple items into one cell! Atomic values only.\n"
                "2. **2NF:** In 1NF + No half-baked composite dependencies (no partial dependencies).\n"
                "3. **3NF:** In 2NF + Stop passing secrets through middle-men (no transitive dependencies `A -> B -> C`).\n"
                "4. **BCNF:** The boss level: every determinant `X` must be a Super Key."
            )
        elif personality == 'focus':
            reply = (
                "🎯 **Normalization Summary:**\n"
                "• **1NF**: Atomic attributes, no repeating groups.\n"
                "• **2NF**: 1NF + No partial dependencies on composite keys.\n"
                "• **3NF**: 2NF + No transitive dependencies.\n"
                "• **BCNF**: Strict `X -> Y` where `X` is super key."
            )
        else:
            reply = (
                "📊 **DBMS Normalization Hierarchy:**\n\n"
                "1. **1NF (First Normal Form):** Every attribute contains only atomic (indivisible) values, and no repeating groups exist.\n"
                "2. **2NF (Second Normal Form):** In 1NF + **No partial dependencies** (every non-key attribute must depend on the whole primary key).\n"
                "3. **3NF (Third Normal Form):** In 2NF + **No transitive dependencies** (`X -> Y` where neither is a candidate key).\n"
                "4. **BCNF:** For every dependency `X -> Y`, `X` must strictly be a Super Key."
            )

    # 3. SQL Joins & Queries
    elif 'join' in message or 'inner join' in message or 'left join' in message or 'outer join' in message:
        if personality == 'friend':
            reply = (
                "🔗 **SQL Joins — The Friendship Analogy 😂:**\n\n"
                "• **INNER JOIN:** Only invites mutual friends that both tables agree on.\n"
                "• **LEFT JOIN:** Keeps everyone on the Left table; Right table friends come if they match, else they ghost (NULL)!\n"
                "• **RIGHT JOIN:** Flips it — everyone on the Right stays, Left ghosts if no match.\n"
                "• **FULL JOIN:** The massive party where everyone gets in regardless!\n\n"
                "```sql\n"
                "SELECT s.name, c.course_name\n"
                "FROM STUDENT s\n"
                "INNER JOIN ENROLLMENT e ON s.student_id = e.student_id\n"
                "INNER JOIN COURSE c ON e.course_id = c.course_id;\n"
                "```"
            )
        elif personality == 'focus':
            reply = (
                "🎯 **SQL Joins:**\n"
                "• `INNER JOIN`: Intersection (matching keys only).\n"
                "• `LEFT JOIN`: All left rows + matched right (NULL otherwise).\n"
                "• `RIGHT JOIN`: All right rows + matched left.\n"
                "• `FULL OUTER`: Union of left and right."
            )
        else:
            reply = (
                "🔗 **SQL Join Master Guide:**\n\n"
                "• **INNER JOIN:** Returns only rows where matching values exist in both tables.\n"
                "• **LEFT JOIN:** Returns all rows from the left table, plus matched rows from the right (or NULL if no match).\n"
                "• **RIGHT JOIN:** Returns all rows from the right table, plus matched rows from the left.\n"
                "• **FULL OUTER JOIN:** Returns all records when there is a match in either left or right table.\n\n"
                "```sql\n"
                "SELECT s.name, c.course_name\n"
                "FROM STUDENT s\n"
                "INNER JOIN ENROLLMENT e ON s.student_id = e.student_id\n"
                "INNER JOIN COURSE c ON e.course_id = c.course_id;\n"
                "```"
            )
    elif 'where vs having' in message or ('where' in message and 'having' in message):
        reply = (
            "⚖️ **WHERE vs HAVING Clauses:**\n\n"
            "• **WHERE:** Filters individual rows *before* any groupings or aggregations take place.\n"
            "• **HAVING:** Filters aggregated groups *after* the `GROUP BY` clause is evaluated.\n\n"
            "```sql\n"
            "SELECT course_id, COUNT(*) as student_count\n"
            "FROM ENROLLMENT\n"
            "WHERE enrollment_date >= '2026-01-01'\n"
            "GROUP BY course_id\n"
            "HAVING COUNT(*) > 5;\n"
            "```"
        )

    # 4. ACID Properties & Transactions
    elif 'acid' in message or 'transaction' in message or 'atomicity' in message or 'deadlock' in message:
        reply = (
            "🛡️ **ACID Properties of Database Transactions:**\n\n"
            "• **Atomicity:** All-or-Nothing. If one operation fails, the entire transaction rolls back.\n"
            "• **Consistency:** Database transitions only from one valid state to another, upholding all constraints.\n"
            "• **Isolation:** Concurrent transactions execute independently without interference (levels: Read Uncommitted to Serializable).\n"
            "• **Durability:** Once committed, changes survive system reboots or power failures."
        )

    # 5. Indexing & Optimization
    elif 'index' in message or 'b-tree' in message or 'clustered' in message:
        reply = (
            "⚡ **Database Indexing:**\n\n"
            "• **Clustered Index:** Defines the physical order of data rows on disk (only 1 per table, typically the Primary Key).\n"
            "• **Non-Clustered Index:** Creates a separate B-Tree search structure pointing to table records.\n"
            "• **Performance:** Speeds up `SELECT ... WHERE` lookups from `O(N)` table scans to `O(log N)` index searches!"
        )

    # 6. Keys & Relational Algebra
    elif 'primary key' in message or 'foreign key' in message or 'candidate key' in message:
        reply = (
            "🔑 **Relational Keys Overview:**\n\n"
            "• **Primary Key:** Uniquely identifies each record; cannot contain NULL values.\n"
            "• **Candidate Key:** Minimal set of attributes that can uniquely identify a tuple.\n"
            "• **Foreign Key:** Attribute referencing the Primary Key of another table, ensuring Referential Integrity.\n"
            "• **Super Key:** Any set of attributes containing a candidate key."
        )
    elif 'relational algebra' in message or 'algebra' in message or 'projection' in message or 'selection' in message:
        reply = (
            "📐 **Relational Algebra Core Operators:**\n\n"
            "• **Selection (σ):** Selects tuples satisfying a condition (corresponds to `WHERE`).\n"
            "• **Projection (π):** Selects specified columns (corresponds to `SELECT column1, column2`).\n"
            "• **Cartesian Product (×):** Combines every tuple of R with every tuple of S.\n"
            "• **Join (⋈):** Filters Cartesian product on equality condition.\n"
            "• **Union (∪) & Difference (−):** Set operations requiring union-compatible schemas."
        )

    # 7. Student Diagnostics & Platform Integration (Ensuring Test Compatibility)
    elif 'dna' in message or 'weak' in message or 'topic' in message:
        prefix = f"Hey {student_name}! " if student_name else "Hello! "
        if personality == 'friend':
            reply = (
                f"{prefix}Okay, we definitely need to check your **'My Learning DNA'** dashboard! 😂 "
                f"Currently, **{weak_topic_name}** is acting a bit stubborn. Let's do 5 quick questions together and conquer it!"
            )
        elif personality == 'celebration':
            reply = (
                f"🎉 {prefix}Let's turn weaknesses into SUPERPOWERS! Jump into **'My Learning DNA'**! "
                f"Leveling up in **{weak_topic_name}** will skyrocket your mastery score to 100%!"
            )
        elif personality == 'focus':
            reply = (
                f"🎯 **Diagnostic Target:** Focus on **{weak_topic_name}**.\n"
                f"Details tracked in **'My Learning DNA'**. Complete practice quiz to rectify."
            )
        else:
            reply = (
                f"{prefix}Check out your **'My Learning DNA'** dashboard! It identifies your weak topics based on quiz attempts and gives personalized study recommendations. "
                f"Currently, your key focus area is **{weak_topic_name}**. Attempting targeted practice quizzes will rapidly elevate your mastery score!"
            )
    elif 'streak' in message or 'fire' in message:
        if personality == 'celebration':
            reply = f"🔥 **BOOM! {streak_days} DAYS! You're on absolute fire!** 🔥 Keep logging in daily to unlock the prestigious '7-Day Streak' badge! You're unstoppable!"
        elif personality == 'friend':
            reply = f"Ayy, {streak_days} day streak! 🔥 Keep it going, don't let the flame die today! Build your habit to grab the '7-Day Streak' badge!"
        else:
            prefix = f"{student_name}, your" if student_name else "Your"
            reply = f"{prefix} Learning Streak 🔥 tracks consecutive daily logins! Log in daily and take quizzes to build your streak and unlock the '7-Day Streak' badge!"
    elif 'badge' in message or 'achievement' in message:
        if personality == 'celebration':
            reply = "🏆 **BADGES & TROPHIES!** Earn 'Quiz Master' (100% score), 'Course Finisher' (100% completion), and 'Knowledge Seeker'! Check 'My Learning DNA' to inspect your unlocked trophies!"
        else:
            reply = "You can earn badges like 'Quiz Master' (score 100%), 'Course Finisher' (100% completion), and 'Knowledge Seeker'. Check your 'My Learning DNA' dashboard to see unlocked badges!"
    elif 'group' in message or 'discussion' in message:
        reply = "Study Groups allow you to chat with fellow enrolled students. Join a group from the Study Groups tab or directly inside your course player."
    elif 'quiz' in message or 'test' in message:
        reply = "To attempt a quiz, navigate to your Student Portal, open your enrolled course player, and click 'Attempt Quiz Now'. Scores are calculated instantly!"
    elif 'recommend' in message or 'what should i study' in message or 'next' in message:
        reply = (
            f"🚀 **Personalized Study Plan for You:**\n\n"
            f"1. **Review Weak Topic:** Focus on `{weak_topic_name}` in the course materials.\n"
            f"2. **Daily Streak:** Take today's quiz to keep your active streak burning!\n"
            f"3. **Study Circle:** Connect with fellow peers in the Study Groups to discuss tricky questions."
        )
    elif 'hello' in message or 'hi' in message or 'hey' in message:
        greeting_name = f", {student_name}" if student_name else ""
        if personality == 'friend':
            reply = f"Yo{greeting_name}! 👋 Pulse here with the headphones! Ready to crush some database queries today? Drop any question on me!"
        elif personality == 'celebration':
            reply = f"🎉 Hey there{greeting_name}! Pulse is hyped to study with you today! Let's conquer some SQL queries and rack up XP!"
        elif personality == 'focus':
            reply = f"Greetings{greeting_name}. Pulse ready. What database topic are we mastering?"
        else:
            reply = f"Hello{greeting_name}! 👋 I am **Pulse** 🤖, your smart database companion. Ask me about SQL Joins, Normalization, ACID, take a quick quiz, or let me guide your weak topics!"
    else:
        if personality == 'friend':
            reply = "Haha, I'm listening! Ask me anything about SQL, Joins, Normalization, or hit 'Quiz me' to test your skills! 😂"
        elif personality == 'celebration':
            reply = "🎉 Let's keep the momentum going! Ask me about DBMS concepts, quizzes, streaks, or say 'Quiz me' to test your knowledge!"
        else:
            reply = (
                "Hello! I am Pulse 🤖, your intelligent AI study assistant. "
                "Ask me about your quizzes, learning streaks, badges, study groups, or weak topics! "
                "You can also ask me technical DBMS questions like *'Explain BCNF'*, *'WHERE vs HAVING'*, *'SQL Joins'*, or type *'Quiz me'* for a practice problem!"
            )
        
    return jsonify({'reply': reply})

# ----------------------------------------------------
# FEATURE: DAILY DBMS BRAIN-TEASER CHALLENGE API
# ----------------------------------------------------
@app.route('/api/daily_challenge', methods=['GET', 'POST'])
def api_daily_challenge():
    challenges = [
        {
            'id': 1,
            'question': 'Which Normal Form specifically requires that a relation has NO transitive functional dependencies for non-prime attributes?',
            'options': [
                '1NF (First Normal Form)',
                '2NF (Second Normal Form)',
                '3NF (Third Normal Form)',
                'BCNF (Boyce-Codd Normal Form)'
            ],
            'correct_index': 2,
            'explanation': '3NF requires that the table is in 2NF and non-prime attributes must depend ONLY on the primary key, eliminating transitive dependencies (X -> Y -> Z).',
            'topic': 'Database Normalization',
            'difficulty': 'Medium',
            'xp': '+50 XP'
        },
        {
            'id': 2,
            'question': 'Which SQL clause is strictly evaluated AFTER aggregation functions like COUNT() or AVG()?',
            'options': [
                'WHERE',
                'HAVING',
                'ORDER BY',
                'FROM'
            ],
            'correct_index': 1,
            'explanation': 'The HAVING clause filters grouped records created by GROUP BY after aggregate functions have been computed, unlike WHERE which filters raw rows beforehand.',
            'topic': 'SQL Querying',
            'difficulty': 'Easy',
            'xp': '+30 XP'
        },
        {
            'id': 3,
            'question': 'In ACID properties of transactions, which property ensures that once committed, data survives power outages?',
            'options': [
                'Atomicity',
                'Consistency',
                'Isolation',
                'Durability'
            ],
            'correct_index': 3,
            'explanation': 'Durability guarantees that once a database transaction commits, its modifications are permanently written to non-volatile storage (WAL/Disk).',
            'topic': 'ACID Transactions',
            'difficulty': 'Easy',
            'xp': '+40 XP'
        }
    ]
    
    if request.method == 'POST':
        data = request.get_json() or {}
        challenge_id = data.get('challenge_id', 1)
        selected_index = data.get('selected_index')
        
        challenge = next((c for c in challenges if c['id'] == challenge_id), challenges[0])
        is_correct = (selected_index == challenge['correct_index'])
        
        # Award XP or record streak engagement if student is logged in
        if session.get('user_id') and session.get('role') == 'student' and is_correct:
            update_student_streak(session['user_id'])
            evaluate_and_award_badges(session['user_id'])
            
        return jsonify({
            'correct': is_correct,
            'correct_index': challenge['correct_index'],
            'explanation': challenge['explanation'],
            'xp': challenge['xp'] if is_correct else '+0 XP'
        })
        
    # GET returns today's challenge
    today_index = date.today().day % len(challenges)
    return jsonify(challenges[today_index])

# ----------------------------------------------------
# AUTHENTICATION
# ----------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'student')
        
        user = None
        if role == 'student':
            user = query_db("SELECT * FROM STUDENT WHERE email = %s", [email], one=True)
            id_field = 'student_id'
        elif role == 'instructor':
            user = query_db("SELECT * FROM INSTRUCTOR WHERE email = %s", [email], one=True)
            id_field = 'instructor_id'
        elif role == 'admin':
            user = query_db("SELECT * FROM ADMIN WHERE email = %s", [email], one=True)
            id_field = 'admin_id'
            
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user[id_field]
            session['name'] = user['name']
            session['email'] = user['email']
            session['role'] = role
            
            if role == 'student':
                update_student_streak(user['student_id'])
                evaluate_and_award_badges(user['student_id'])
                
            flash(f"Welcome back, {user['name']}!", 'success')
            
            if role == 'student':
                return redirect(url_for('student_dashboard'))
            elif role == 'instructor':
                return redirect(url_for('instructor_dashboard'))
            elif role == 'admin':
                return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid email, password, or selected role.", "danger")
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'student')
        
        if not name or not email or not password:
            flash("Please fill in all fields.", "warning")
            return redirect(url_for('register'))
            
        hashed_pw = generate_password_hash(password)
        
        try:
            if role == 'student':
                sid = execute_db("INSERT INTO STUDENT (name, email, password) VALUES (%s, %s, %s)", [name, email, hashed_pw])
                execute_db("INSERT INTO STREAK (student_id, current_streak, max_streak) VALUES (%s, 1, 1)", [sid])
                evaluate_and_award_badges(sid)
            elif role == 'instructor':
                execute_db("INSERT INTO INSTRUCTOR (name, email, password) VALUES (%s, %s, %s)", [name, email, hashed_pw])
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for('login'))
        except Exception:
            flash("Email address already registered.", "danger")
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('index'))

# ----------------------------------------------------
# STUDENT MODULE
# ----------------------------------------------------
@app.route('/student/dashboard')
@login_required('student')
def student_dashboard():
    student_id = session['user_id']
    
    enrolled_courses = query_db("""
        SELECT c.*, i.name as instructor_name, e.enrollment_date, e.completion_percentage
        FROM ENROLLMENT e
        JOIN COURSE c ON e.course_id = c.course_id
        JOIN INSTRUCTOR i ON c.instructor_id = i.instructor_id
        WHERE e.student_id = %s
        ORDER BY e.enrollment_id DESC
    """, [student_id])
    
    all_courses = query_db("""
        SELECT c.*, i.name as instructor_name
        FROM COURSE c
        JOIN INSTRUCTOR i ON c.instructor_id = i.instructor_id
        WHERE c.course_id NOT IN (SELECT course_id FROM ENROLLMENT WHERE student_id = %s)
        ORDER BY c.course_id DESC
    """, [student_id])
    
    results = query_db("""
        SELECT r.*, q.quiz_name, c.course_name
        FROM RESULT r
        JOIN QUIZ q ON r.quiz_id = q.quiz_id
        JOIN COURSE c ON q.course_id = c.course_id
        WHERE r.student_id = %s
        ORDER BY r.attempted_at DESC
    """, [student_id])
    
    weak_topics = get_student_weak_topics(student_id)
    
    badges = query_db("""
        SELECT b.*, sb.earned_at
        FROM STUDENT_BADGE sb
        JOIN BADGE b ON sb.badge_id = b.badge_id
        WHERE sb.student_id = %s
        ORDER BY sb.earned_at DESC
    """, [student_id])
    
    return render_template('student_dashboard.html', 
                           enrolled_courses=enrolled_courses, 
                           all_courses=all_courses, 
                           results=results,
                           weak_topics=weak_topics,
                           badges=badges)

# ----------------------------------------------------
# FEATURE 6: "MY LEARNING DNA" DASHBOARD ROUTE
# ----------------------------------------------------
@app.route('/student/learning_dna')
@login_required('student')
def learning_dna():
    student_id = session['user_id']
    
    streak = query_db("SELECT * FROM STREAK WHERE student_id = %s", [student_id], one=True) or {'current_streak': 1, 'max_streak': 1}
    weak_topics = get_student_weak_topics(student_id)
    
    earned_badges = query_db("""
        SELECT b.*, sb.earned_at
        FROM STUDENT_BADGE sb
        JOIN BADGE b ON sb.badge_id = b.badge_id
        WHERE sb.student_id = %s
        ORDER BY sb.earned_at DESC
    """, [student_id])
    
    all_badges = query_db("SELECT * FROM BADGE")
    earned_ids = [b['badge_id'] for b in earned_badges]
    
    for b in all_badges:
        b['is_earned'] = b['badge_id'] in earned_ids
        
    study_groups = query_db("""
        SELECT sg.*, c.course_name,
               (SELECT COUNT(*) FROM GROUP_MEMBER gm WHERE gm.group_id = sg.group_id) as member_count
        FROM STUDY_GROUP sg
        JOIN COURSE c ON sg.course_id = c.course_id
        JOIN GROUP_MEMBER gm ON sg.group_id = gm.group_id
        WHERE gm.student_id = %s
    """, [student_id])
    
    results = query_db("""
        SELECT r.*, q.quiz_name, c.course_name
        FROM RESULT r
        JOIN QUIZ q ON r.quiz_id = q.quiz_id
        JOIN COURSE c ON q.course_id = c.course_id
        WHERE r.student_id = %s
        ORDER BY r.attempted_at DESC
    """, [student_id])
    
    reports = query_db("""
        SELECT r.*, c.course_name
        FROM REPORTED_CONTENT r
        JOIN COURSE c ON r.course_id = c.course_id
        WHERE r.student_id = %s
        ORDER BY r.reported_at DESC
    """, [student_id])
    
    # Calculate DNA overall score
    avg_score = query_db("SELECT AVG(percentage) as avg FROM RESULT WHERE student_id = %s", [student_id], one=True)['avg'] or 0
    dna_score = int((avg_score * 0.5) + (min(100, streak['current_streak'] * 10) * 0.3) + (len(earned_badges) * 5))
    dna_score = min(100, max(10, dna_score))
    
    return render_template('learning_dna.html',
                           streak=streak,
                           weak_topics=weak_topics,
                           all_badges=all_badges,
                           study_groups=study_groups,
                           results=results,
                           reports=reports,
                           dna_score=dna_score)

# ----------------------------------------------------
# FEATURE 5: STUDY GROUPS & DISCUSSIONS
# ----------------------------------------------------
@app.route('/study_groups')
@login_required()
def study_groups_list():
    student_id = session.get('user_id')
    groups = query_db("""
        SELECT sg.*, c.course_name,
               (SELECT COUNT(*) FROM GROUP_MEMBER gm WHERE gm.group_id = sg.group_id) as member_count,
               EXISTS(SELECT 1 FROM GROUP_MEMBER gm WHERE gm.group_id = sg.group_id AND gm.student_id = %s) as is_member
        FROM STUDY_GROUP sg
        JOIN COURSE c ON sg.course_id = c.course_id
        ORDER BY sg.group_id DESC
    """, [student_id])
    
    return render_template('study_groups.html', groups=groups)

@app.route('/study_group/<int:group_id>')
@login_required()
def study_group_view(group_id):
    group = query_db("""
        SELECT sg.*, c.course_name
        FROM STUDY_GROUP sg
        JOIN COURSE c ON sg.course_id = c.course_id
        WHERE sg.group_id = %s
    """, [group_id], one=True)
    
    if not group:
        flash("Study group not found.", "danger")
        return redirect(url_for('study_groups_list'))
        
    members = query_db("""
        SELECT s.name, s.email, gm.joined_at
        FROM GROUP_MEMBER gm
        JOIN STUDENT s ON gm.student_id = s.student_id
        WHERE gm.group_id = %s
    """, [group_id])
    
    messages = query_db("""
        SELECT gm.*, s.name as sender_name
        FROM GROUP_MESSAGE gm
        JOIN STUDENT s ON gm.student_id = s.student_id
        WHERE gm.group_id = %s
        ORDER BY gm.posted_at ASC
    """, [group_id])
    
    is_member = False
    if session.get('role') == 'student':
        is_member = query_db("SELECT 1 FROM GROUP_MEMBER WHERE group_id = %s AND student_id = %s", 
                             [group_id, session['user_id']], one=True) is not None
                             
    return render_template('study_group_view.html', group=group, members=members, messages=messages, is_member=is_member)

@app.route('/study_group/join/<int:group_id>', methods=['POST'])
@login_required('student')
def join_study_group(group_id):
    student_id = session['user_id']
    try:
        execute_db("INSERT INTO GROUP_MEMBER (group_id, student_id) VALUES (%s, %s)", [group_id, student_id])
        flash("Joined study group successfully!", "success")
    except Exception:
        flash("You are already a member of this group.", "info")
    return redirect(url_for('study_group_view', group_id=group_id))

@app.route('/study_group/post/<int:group_id>', methods=['POST'])
@login_required('student')
def post_group_message(group_id):
    message_text = request.form.get('message_text', '').strip()
    if message_text:
        execute_db("INSERT INTO GROUP_MESSAGE (group_id, student_id, message_text) VALUES (%s, %s, %s)",
                   [group_id, session['user_id'], message_text])
        flash("Message posted to group.", "success")
    return redirect(url_for('study_group_view', group_id=group_id))

# ----------------------------------------------------
# ENROLLMENT & COURSE PLAYER
# ----------------------------------------------------
@app.route('/enroll/<int:course_id>', methods=['POST'])
@login_required('student')
def enroll_course(course_id):
    student_id = session['user_id']
    try:
        execute_db("INSERT INTO ENROLLMENT (student_id, course_id) VALUES (%s, %s)", [student_id, course_id])
        
        # Auto create / join study group for course
        group = query_db("SELECT * FROM STUDY_GROUP WHERE course_id = %s", [course_id], one=True)
        if not group:
            c = query_db("SELECT course_name FROM COURSE WHERE course_id = %s", [course_id], one=True)
            gid = execute_db("INSERT INTO STUDY_GROUP (course_id, group_name, description) VALUES (%s, %s, %s)",
                             [course_id, f"{c['course_name']} Study Circle", "Group for course discussions"])
        else:
            gid = group['group_id']
        
        try:
            execute_db("INSERT INTO GROUP_MEMBER (group_id, student_id) VALUES (%s, %s)", [gid, student_id])
        except Exception:
            pass
            
        evaluate_and_award_badges(student_id)
        flash("Enrolled in course successfully!", "success")
    except Exception:
        flash("You are already enrolled in this course.", "info")
    return redirect(url_for('student_dashboard'))

@app.route('/course/<int:course_id>')
@login_required()
def course_view(course_id):
    course = query_db("""
        SELECT c.*, i.name as instructor_name, i.email as instructor_email
        FROM COURSE c
        JOIN INSTRUCTOR i ON c.instructor_id = i.instructor_id
        WHERE c.course_id = %s
    """, [course_id], one=True)
    
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for('index'))
        
    materials = query_db("SELECT * FROM MATERIAL WHERE course_id = %s ORDER BY material_id ASC", [course_id])
    quizzes = query_db("SELECT * FROM QUIZ WHERE course_id = %s ORDER BY quiz_id ASC", [course_id])
    
    study_group = query_db("SELECT * FROM STUDY_GROUP WHERE course_id = %s", [course_id], one=True)
    group_messages = []
    if study_group:
        group_messages = query_db("""
            SELECT gm.*, s.name as sender_name
            FROM GROUP_MESSAGE gm
            JOIN STUDENT s ON gm.student_id = s.student_id
            WHERE gm.group_id = %s
            ORDER BY gm.posted_at DESC LIMIT 5
        """, [study_group['group_id']])
    
    is_enrolled = False
    enrollment = None
    if session.get('role') == 'student':
        enrollment = query_db("SELECT * FROM ENROLLMENT WHERE student_id = %s AND course_id = %s", 
                              [session['user_id'], course_id], one=True)
        is_enrolled = (enrollment is not None)
        
    return render_template('course_view.html', 
                           course=course, 
                           materials=materials, 
                           quizzes=quizzes, 
                           is_enrolled=is_enrolled, 
                           enrollment=enrollment,
                           study_group=study_group,
                           group_messages=group_messages)

@app.route('/quiz/<int:quiz_id>', methods=['GET', 'POST'])
@login_required('student')
def take_quiz(quiz_id):
    student_id = session['user_id']
    quiz = query_db("""
        SELECT q.*, c.course_name, c.course_id
        FROM QUIZ q
        JOIN COURSE c ON q.course_id = c.course_id
        WHERE q.quiz_id = %s
    """, [quiz_id], one=True)
    
    if not quiz:
        flash("Quiz not found.", "danger")
        return redirect(url_for('student_dashboard'))
        
    questions = query_db("SELECT * FROM QUESTION WHERE quiz_id = %s", [quiz_id])
    
    if request.method == 'POST':
        score = 0
        total = len(questions)
        for q in questions:
            user_ans = request.form.get(f"q_{q['question_id']}")
            if user_ans and user_ans.strip().upper() == q['correct_answer'].strip().upper():
                score += 1
                
        percentage = round((score / total * 100), 2) if total > 0 else 0
        
        execute_db("""
            INSERT INTO RESULT (student_id, quiz_id, score, total_questions, percentage)
            VALUES (%s, %s, %s, %s, %s)
        """, [student_id, quiz_id, score, total, percentage])
        
        execute_db("""
            UPDATE ENROLLMENT 
            SET completion_percentage = CASE WHEN completion_percentage + 25 > 100 THEN 100 ELSE completion_percentage + 25 END
            WHERE student_id = %s AND course_id = %s
        """, [student_id, quiz['course_id']])
        
        evaluate_and_award_badges(student_id)
        
        flash(f"Quiz completed! You scored {score}/{total} ({percentage}%).", "success" if percentage >= quiz['pass_mark'] else "warning")
        return redirect(url_for('student_dashboard'))
        
    return render_template('take_quiz.html', quiz=quiz, questions=questions)

@app.route('/report_content/<int:course_id>', methods=['POST'])
@login_required('student')
def report_content(course_id):
    reason = request.form.get('reason', '').strip()
    if reason:
        execute_db("INSERT INTO REPORTED_CONTENT (student_id, course_id, reason) VALUES (%s, %s, %s)", 
                   [session['user_id'], course_id, reason])
        flash("Report submitted to platform administration.", "info")
    return redirect(url_for('course_view', course_id=course_id))

# ----------------------------------------------------
# INSTRUCTOR MODULE
# ----------------------------------------------------
@app.route('/instructor/dashboard')
@login_required('instructor')
def instructor_dashboard():
    instructor_id = session['user_id']
    
    courses = query_db("""
        SELECT c.*,
               (SELECT COUNT(*) FROM ENROLLMENT e WHERE e.course_id = c.course_id) as student_count,
               (SELECT COUNT(*) FROM MATERIAL m WHERE m.course_id = c.course_id) as material_count,
               (SELECT COUNT(*) FROM QUIZ q WHERE q.course_id = c.course_id) as quiz_count
        FROM COURSE c
        WHERE c.instructor_id = %s
        ORDER BY c.course_id DESC
    """, [instructor_id])
    
    performances = query_db("""
        SELECT r.*, s.name as student_name, q.quiz_name, c.course_name
        FROM RESULT r
        JOIN STUDENT s ON r.student_id = s.student_id
        JOIN QUIZ q ON r.quiz_id = q.quiz_id
        JOIN COURSE c ON q.course_id = c.course_id
        WHERE c.instructor_id = %s
        ORDER BY r.attempted_at DESC LIMIT 20
    """, [instructor_id])
    
    return render_template('instructor_dashboard.html', courses=courses, performances=performances)

@app.route('/instructor/course/create', methods=['POST'])
@login_required('instructor')
def create_course():
    name = request.form.get('course_name', '').strip()
    desc = request.form.get('description', '').strip()
    instructor_id = session['user_id']
    
    if name and desc:
        cid = execute_db("INSERT INTO COURSE (course_name, description, instructor_id) VALUES (%s, %s, %s)", 
                         [name, desc, instructor_id])
        # Auto create study group for course
        execute_db("INSERT INTO STUDY_GROUP (course_id, group_name, description) VALUES (%s, %s, %s)",
                   [cid, f"{name} Discussion Group", f"Official study circle for {name}"])
        flash("New course created successfully!", "success")
    else:
        flash("Please provide both course title and description.", "warning")
    return redirect(url_for('instructor_dashboard'))

@app.route('/instructor/material/add/<int:course_id>', methods=['POST'])
@login_required('instructor')
def add_material(course_id):
    title = request.form.get('title', '').strip()
    material_type = request.form.get('material_type', 'notes')
    file_url = request.form.get('file_url', '').strip()
    
    if title and file_url:
        execute_db("INSERT INTO MATERIAL (course_id, title, material_type, file_url) VALUES (%s, %s, %s, %s)", 
                   [course_id, title, material_type, file_url])
        flash("Study material added successfully!", "success")
    return redirect(url_for('course_view', course_id=course_id))

@app.route('/instructor/quiz/create/<int:course_id>', methods=['POST'])
@login_required('instructor')
def create_quiz(course_id):
    quiz_name = request.form.get('quiz_name', '').strip()
    pass_mark = int(request.form.get('pass_mark', 50))
    
    if quiz_name:
        quiz_id = execute_db("INSERT INTO QUIZ (course_id, quiz_name, pass_mark) VALUES (%s, %s, %s)", 
                             [course_id, quiz_name, pass_mark])
        
        questions = request.form.getlist('question[]')
        opt_a = request.form.getlist('option_a[]')
        opt_b = request.form.getlist('option_b[]')
        opt_c = request.form.getlist('option_c[]')
        opt_d = request.form.getlist('option_d[]')
        correct = request.form.getlist('correct_answer[]')
        topics = request.form.getlist('topic[]')
        
        for i in range(len(questions)):
            if questions[i].strip():
                t = topics[i] if i < len(topics) and topics[i].strip() else 'General DBMS'
                execute_db("""
                    INSERT INTO QUESTION (quiz_id, question, option_a, option_b, option_c, option_d, correct_answer, topic)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, [quiz_id, questions[i], opt_a[i], opt_b[i], opt_c[i], opt_d[i], correct[i], t])
                
        flash("Quiz and questions published successfully!", "success")
    return redirect(url_for('course_view', course_id=course_id))

@app.route('/instructor/course/delete/<int:course_id>', methods=['POST'])
@login_required('instructor')
def instructor_delete_course(course_id):
    execute_db("DELETE FROM COURSE WHERE course_id = %s AND instructor_id = %s", [course_id, session['user_id']])
    flash("Course deleted.", "info")
    return redirect(url_for('instructor_dashboard'))

# ----------------------------------------------------
# ADMIN MODULE
# ----------------------------------------------------
@app.route('/admin/dashboard')
@login_required('admin')
def admin_dashboard():
    students = query_db("SELECT * FROM STUDENT ORDER BY student_id DESC")
    instructors = query_db("SELECT * FROM INSTRUCTOR ORDER BY instructor_id DESC")
    courses = query_db("""
        SELECT c.*, i.name as instructor_name,
               (SELECT COUNT(*) FROM ENROLLMENT e WHERE e.course_id = c.course_id) as enrolled_count
        FROM COURSE c
        JOIN INSTRUCTOR i ON c.instructor_id = i.instructor_id
        ORDER BY c.course_id DESC
    """)
    reports = query_db("""
        SELECT r.*, s.name as student_name, c.course_name
        FROM REPORTED_CONTENT r
        JOIN STUDENT s ON r.student_id = s.student_id
        JOIN COURSE c ON r.course_id = c.course_id
        ORDER BY r.reported_at DESC
    """)
    
    stats = {
        'total_students': len(students),
        'total_instructors': len(instructors),
        'total_courses': len(courses),
        'total_enrollments': query_db("SELECT COUNT(*) as cnt FROM ENROLLMENT", one=True)['cnt'],
        'avg_score': query_db("SELECT AVG(percentage) as avg FROM RESULT", one=True)['avg'] or 0
    }
    
    return render_template('admin_dashboard.html', 
                           students=students, 
                           instructors=instructors, 
                           courses=courses, 
                           reports=reports, 
                           stats=stats)

@app.route('/admin/user/delete/<role>/<int:user_id>', methods=['POST'])
@login_required('admin')
def admin_delete_user(role, user_id):
    if role == 'student':
        execute_db("DELETE FROM STUDENT WHERE student_id = %s", [user_id])
    elif role == 'instructor':
        execute_db("DELETE FROM INSTRUCTOR WHERE instructor_id = %s", [user_id])
    flash(f"{role.capitalize()} account removed.", "info")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/course/delete/<int:course_id>', methods=['POST'])
@login_required('admin')
def admin_delete_course(course_id):
    execute_db("DELETE FROM COURSE WHERE course_id = %s", [course_id])
    flash("Course removed by administrator.", "info")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/report/resolve/<int:report_id>', methods=['POST'])
@login_required('admin')
def admin_resolve_report(report_id):
    execute_db("UPDATE REPORTED_CONTENT SET status = 'resolved' WHERE report_id = %s", [report_id])
    flash("Report marked as resolved.", "success")
    return redirect(url_for('admin_dashboard'))


# ============================================================
# 5-DIMENSION LEARNER-CENTERED ARCHITECTURE ROUTES
# ============================================================

# Helper: ensure garden row exists for student
def ensure_garden(student_id):
    g = query_db("SELECT * FROM LEARNING_GARDEN WHERE student_id = %s", [student_id], one=True)
    if not g:
        execute_db("INSERT INTO LEARNING_GARDEN (student_id) VALUES (%s)", [student_id])
        g = query_db("SELECT * FROM LEARNING_GARDEN WHERE student_id = %s", [student_id], one=True)
    return g

# Helper: get or init topic mastery rows for a student
def get_topic_mastery_map(student_id):
    rows = query_db("SELECT * FROM TOPIC_MASTERY WHERE student_id = %s ORDER BY subject_area, topic_name", [student_id])
    if not rows:
        default_topics = [
            ('SQL Joins & Grouping', 'DBMS', 'needs_attention', 30),
            ('Normalization & Dependencies', 'DBMS', 'needs_attention', 25),
            ('ACID Transactions', 'DBMS', 'learning', 60),
            ('Relational Keys', 'DBMS', 'mastered', 100),
            ('Relational Algebra', 'DBMS', 'learning', 55),
            ('Flask Web Routing', 'Web Dev', 'learning', 45),
            ('HTTP & REST APIs', 'Web Dev', 'not_explored', 0),
            ('Arrays & Sorting', 'DSA', 'not_explored', 0),
            ('Trees & Graphs', 'DSA', 'not_explored', 0),
            ('Process Scheduling', 'OS', 'not_explored', 0),
            ('TCP/IP & Networking', 'CN', 'not_explored', 0),
            ('OOP Principles', 'OOP', 'not_explored', 0)
        ]
        for topic, subj, status, xp in default_topics:
            try:
                execute_db("""
                    INSERT INTO TOPIC_MASTERY (student_id, topic_name, subject_area, status, xp_earned)
                    VALUES (%s, %s, %s, %s, %s)
                """, [student_id, topic, subj, status, xp])
            except Exception:
                pass
        rows = query_db("SELECT * FROM TOPIC_MASTERY WHERE student_id = %s ORDER BY subject_area, topic_name", [student_id])
    return rows or []


# -------------------------------------------------------
# DIMENSION 1: LEARNING COMPASS
# -------------------------------------------------------
@app.route('/student/compass')
@login_required('student')
def learning_compass():
    student_id = session['user_id']
    
    # Fetch mastery data to drive compass directions
    mastery_rows = get_topic_mastery_map(student_id)
    
    mastered = [r for r in mastery_rows if r['status'] == 'mastered']
    learning = [r for r in mastery_rows if r['status'] == 'learning']
    needs_attention = [r for r in mastery_rows if r['status'] == 'needs_attention']
    not_explored = [r for r in mastery_rows if r['status'] == 'not_explored']
    
    # Compute compass direction strengths (% of topics in each direction)
    total = len(mastery_rows) or 1
    compass = {
        'master': {
            'count': len(mastered),
            'pct': int(len(mastered) / total * 100),
            'topics': mastered[:3],
            'label': 'Master',
            'emoji': '🏆',
            'desc': 'Topics you own completely. Ready to teach someone?',
            'action': 'Teach Someone',
            'action_url': '/student/mirror'
        },
        'revise': {
            'count': len(needs_attention),
            'pct': int(len(needs_attention) / total * 100),
            'topics': needs_attention[:3],
            'label': 'Revise',
            'emoji': '🔄',
            'desc': 'These topics need a little love. Your Recovery Lab is ready.',
            'action': 'Go to Recovery Lab',
            'action_url': '/student/recovery'
        },
        'explore': {
            'count': len(not_explored),
            'pct': int(len(not_explored) / total * 100),
            'topics': not_explored[:3],
            'label': 'Explore',
            'emoji': '🚀',
            'desc': 'Fresh territory! These topics are waiting to be discovered.',
            'action': 'Browse Skill Map',
            'action_url': '/student/skill_map'
        },
        'create': {
            'count': len(learning),
            'pct': int(len(learning) / total * 100),
            'topics': learning[:3],
            'label': 'Practice',
            'emoji': '⚡',
            'desc': 'You are actively building these skills. Keep the momentum!',
            'action': 'View All Courses',
            'action_url': '/student/dashboard'
        }
    }
    
    # "What should I learn next?" — 3 Possible Futures based on most recent weak topic
    recent_weak = needs_attention[0] if needs_attention else (learning[0] if learning else None)
    three_futures = None
    if recent_weak:
        topic = recent_weak['topic_name']
        three_futures = {
            'topic': topic,
            'subject': recent_weak['subject_area'],
            'strengthen': {
                'label': '💪 Strengthen',
                'title': f'Practice 5 harder {topic} problems',
                'desc': 'Drill deeper into the concept with targeted exercises.',
                'action_label': 'Start Practice',
                'action_url': '/student/recovery'
            },
            'explore_next': {
                'label': '🔵 Explore Next',
                'title': f'Build on {topic} — discover related topics',
                'desc': 'See how this connects to other areas in your Skill Universe.',
                'action_label': 'Open Skill Map',
                'action_url': '/student/skill_map'
            },
            'apply': {
                'label': '🟢 Apply It',
                'title': f'Use {topic} in a real project or group challenge',
                'desc': 'Solidify by teaching or applying in a Study Group project.',
                'action_label': 'Teach Someone',
                'action_url': '/student/mirror'
            }
        }
    
    # Active Learning Modes
    learning_modes = [
        {'key': 'sprint', 'emoji': '⚡', 'label': 'Sprint', 'time': '10 min', 'desc': 'Quick review — 5 fast questions', 'color': '#f59e0b'},
        {'key': 'deep_dive', 'emoji': '🧠', 'label': 'Deep Dive', 'time': '30 min', 'desc': 'Concept + examples + quiz chain', 'color': '#6366f1'},
        {'key': 'fix_weakness', 'emoji': '🎯', 'label': 'Fix Weakness', 'time': '20 min', 'desc': 'Recovery Lab for your weakest topic', 'color': '#ef4444'},
        {'key': 'explore', 'emoji': '🚀', 'label': 'Explore', 'time': 'Open', 'desc': 'Discover an unexplored topic freely', 'color': '#06b6d4'},
        {'key': 'together', 'emoji': '👥', 'label': 'Together', 'time': '45 min', 'desc': 'Study Group collaborative session', 'color': '#10b981'},
    ]
    
    streak = query_db("SELECT * FROM STREAK WHERE student_id = %s", [student_id], one=True)
    garden = ensure_garden(student_id)
    
    return render_template('learning_compass.html',
        compass=compass,
        three_futures=three_futures,
        learning_modes=learning_modes,
        streak=streak,
        garden=garden,
        mastery_rows=mastery_rows
    )


# -------------------------------------------------------
# DIMENSION 2: SKILL UNIVERSE MAP
# -------------------------------------------------------
@app.route('/student/skill_map')
@login_required('student')
def skill_map():
    student_id = session['user_id']
    mastery_rows = get_topic_mastery_map(student_id)
    
    # Group topics by subject area
    subjects = {}
    for row in mastery_rows:
        area = row['subject_area']
        if area not in subjects:
            subjects[area] = {'name': area, 'topics': [], 'mastered': 0, 'learning': 0, 'needs_attention': 0, 'not_explored': 0}
        subjects[area]['topics'].append(row)
        subjects[area][row['status']] = subjects[area].get(row['status'], 0) + 1
    
    # Add default CSE subjects if not present
    default_subjects = {
        'DBMS': {'emoji': '🗄️', 'color': '#6366f1', 'icon': 'fa-database'},
        'DSA': {'emoji': '🌳', 'color': '#10b981', 'icon': 'fa-code-branch'},
        'Web Dev': {'emoji': '🌐', 'color': '#06b6d4', 'icon': 'fa-globe'},
        'OS': {'emoji': '⚙️', 'color': '#f59e0b', 'icon': 'fa-microchip'},
        'CN': {'emoji': '📡', 'color': '#8b5cf6', 'icon': 'fa-network-wired'},
        'OOP': {'emoji': '🧱', 'color': '#ef4444', 'icon': 'fa-cubes'},
    }
    
    # CSE universe topics for unmapped/new students
    cse_universe = {
        'DBMS': ['SQL Joins & Grouping', 'Normalization & Dependencies', 'ACID Transactions', 'Relational Keys', 'Relational Algebra', 'ER Modeling', 'Indexing & Optimization', 'Transaction Management'],
        'DSA': ['Arrays & Sorting', 'Linked Lists', 'Stacks & Queues', 'Trees & Graphs', 'Dynamic Programming', 'Hashing', 'Recursion', 'Time Complexity'],
        'Web Dev': ['Flask Web Routing', 'HTTP & REST APIs', 'HTML & CSS', 'JavaScript Basics', 'Database Integration', 'Authentication', 'Deployment', 'Frontend Frameworks'],
        'OS': ['Process Scheduling', 'Memory Management', 'File Systems', 'Deadlocks', 'Virtual Memory', 'Synchronization', 'System Calls', 'Paging & Segmentation'],
        'CN': ['TCP/IP & Networking', 'OSI Model', 'Routing Algorithms', 'DNS & HTTP', 'Network Security', 'Socket Programming', 'Subnetting', 'Application Protocols'],
        'OOP': ['OOP Principles', 'Classes & Objects', 'Inheritance', 'Polymorphism', 'Abstraction & Encapsulation', 'Design Patterns', 'SOLID Principles', 'UML Diagrams'],
    }
    
    # Status map from mastery rows
    status_map = {row['topic_name']: row for row in mastery_rows}
    
    garden = ensure_garden(student_id)
    
    return render_template('skill_map.html',
        subjects=subjects,
        default_subjects=default_subjects,
        cse_universe=cse_universe,
        status_map=status_map,
        garden=garden
    )


# -------------------------------------------------------
# DIMENSION 4: LEARNING MIRROR & LIVING GARDEN
# -------------------------------------------------------
@app.route('/student/mirror', methods=['GET', 'POST'])
@login_required('student')
def learning_mirror():
    student_id = session['user_id']
    
    if request.method == 'POST':
        # Handle "Teach Someone" submission
        topic = request.form.get('topic', '').strip()
        subject_area = request.form.get('subject_area', 'DBMS').strip()
        explanation = request.form.get('explanation', '').strip()
        
        if not topic or not explanation or len(explanation) < 30:
            flash("Please write a complete explanation (at least 30 characters) to earn your fruit! 🍎", "warning")
        else:
            # Save explanation
            execute_db("""
                INSERT INTO PEER_EXPLANATION (student_id, topic, subject_area, explanation_text, is_clear, xp_awarded)
                VALUES (%s, %s, %s, %s, 1, 40)
            """, [student_id, topic, subject_area, explanation])
            
            # Award fruit in garden + XP
            execute_db("""
                UPDATE LEARNING_GARDEN SET fruits = fruits + 1, total_xp = total_xp + 40,
                last_updated = CURRENT_TIMESTAMP WHERE student_id = %s
            """, [student_id])
            
            # Award topic mastery boost if topic exists
            execute_db("""
                UPDATE TOPIC_MASTERY SET xp_earned = xp_earned + 20, last_updated = CURRENT_TIMESTAMP
                WHERE student_id = %s AND topic_name = %s
            """, [student_id, topic])
            
            flash(f"🍎 Brilliant! You just explained '{topic}' and earned +40 XP! A fruit grew in your garden!", "success")
        
        return redirect(url_for('learning_mirror'))
    
    # GET: Build mirror data
    garden = ensure_garden(student_id)
    mastery_rows = get_topic_mastery_map(student_id)
    
    # Learning mirror analytics
    results = query_db("""
        SELECT R.score, R.total_questions, R.percentage, R.attempted_at, Q.quiz_name
        FROM RESULT R JOIN QUIZ Q ON R.quiz_id = Q.quiz_id
        WHERE R.student_id = %s ORDER BY R.attempted_at DESC
    """, [student_id])
    
    enrollments = query_db("""
        SELECT E.completion_percentage, C.course_name
        FROM ENROLLMENT E JOIN COURSE C ON E.course_id = C.course_id
        WHERE E.student_id = %s
    """, [student_id])
    
    streak = query_db("SELECT * FROM STREAK WHERE student_id = %s", [student_id], one=True)
    
    # Compute learning mirror profile
    avg_score = sum(r['percentage'] for r in results) / len(results) if results else 0
    avg_completion = sum(e['completion_percentage'] for e in enrollments) / len(enrollments) if enrollments else 0
    mastered_count = len([r for r in mastery_rows if r['status'] == 'mastered'])
    
    # Learner archetype determination
    if avg_score >= 80 and (streak and streak['current_streak'] >= 5):
        archetype = {'label': 'The Consistent Champion', 'emoji': '🏆', 'desc': 'You are disciplined, high-performing, and streak-driven. You show up every day!', 'color': '#f59e0b'}
    elif avg_score >= 70 and mastered_count >= 2:
        archetype = {'label': 'The Deep Thinker', 'emoji': '🧠', 'desc': 'You prioritize understanding over speed. You dig deep before moving forward.', 'color': '#6366f1'}
    elif (streak and streak['current_streak'] >= 3):
        archetype = {'label': 'The Steady Climber', 'emoji': '📈', 'desc': 'You are building momentum one day at a time. Consistency is your superpower!', 'color': '#10b981'}
    else:
        archetype = {'label': 'The Explorer', 'emoji': '🚀', 'desc': 'You are still mapping your territory. Every journey starts with a first step!', 'color': '#06b6d4'}
    
    # Growth advice
    growth_advice = []
    if mastery_rows:
        weak = [r for r in mastery_rows if r['status'] == 'needs_attention']
        if weak:
            growth_advice.append({'icon': '🔄', 'title': f"Work on {weak[0]['topic_name']}", 'desc': 'Your Recovery Lab has a personalized pathway ready for this topic.'})
        not_exp = [r for r in mastery_rows if r['status'] == 'not_explored']
        if not_exp:
            growth_advice.append({'icon': '🚀', 'title': f"Explore {not_exp[0]['topic_name']}", 'desc': f"Venture into {not_exp[0]['subject_area']} — your first steps matter!"})
        if mastered_count > 0:
            growth_advice.append({'icon': '🍎', 'title': 'Teach Someone', 'desc': 'You have mastered topics! Teaching others earns fruits in your garden.'})
    
    # Peer explanations submitted
    peer_explanations = query_db("""
        SELECT * FROM PEER_EXPLANATION WHERE student_id = %s ORDER BY submitted_at DESC LIMIT 5
    """, [student_id]) or []
    
    # Available topics to teach (mastered ones)
    teachable = [r for r in mastery_rows if r['status'] in ('mastered', 'learning')]
    all_topics = [(r['topic_name'], r['subject_area']) for r in mastery_rows]
    
    return render_template('learning_mirror.html',
        garden=garden,
        mastery_rows=mastery_rows,
        results=results,
        enrollments=enrollments,
        streak=streak,
        avg_score=round(avg_score, 1),
        avg_completion=round(avg_completion, 1),
        mastered_count=mastered_count,
        archetype=archetype,
        growth_advice=growth_advice,
        peer_explanations=peer_explanations,
        teachable=teachable,
        all_topics=all_topics
    )


# -------------------------------------------------------
# DIMENSION 3: FAILURE → RECOVERY ENGINE
# -------------------------------------------------------
@app.route('/student/recovery', methods=['GET', 'POST'])
@login_required('student')
def recovery_lab():
    student_id = session['user_id']
    
    if request.method == 'POST':
        action = request.form.get('action', '')
        plan_id = request.form.get('plan_id', type=int)
        
        if action == 'complete_step' and plan_id:
            step = request.form.get('step', type=int)
            step_col_map = {1: 'step1_done', 2: 'step2_done', 3: 'step3_done', 4: 'step4_done'}
            if step in step_col_map:
                col = step_col_map[step]
                execute_db(f"UPDATE RECOVERY_PLAN SET {col} = 1 WHERE plan_id = %s AND student_id = %s", [plan_id, student_id])
                
                # Check if all steps done → mark mastered
                plan = query_db("SELECT * FROM RECOVERY_PLAN WHERE plan_id = %s AND student_id = %s", [plan_id, student_id], one=True)
                if plan and all([plan['step1_done'], plan['step2_done'], plan['step3_done'], plan['step4_done']]):
                    execute_db("UPDATE RECOVERY_PLAN SET status = 'mastered' WHERE plan_id = %s", [plan_id])
                    # Update topic mastery
                    execute_db("""
                        UPDATE TOPIC_MASTERY SET status = 'mastered', xp_earned = xp_earned + 50,
                        last_updated = CURRENT_TIMESTAMP
                        WHERE student_id = %s AND topic_name = %s
                    """, [student_id, plan['topic']])
                    # Award garden flower
                    execute_db("""
                        UPDATE LEARNING_GARDEN SET flowers = flowers + 1, total_xp = total_xp + 50,
                        last_updated = CURRENT_TIMESTAMP WHERE student_id = %s
                    """, [student_id])
                    flash(f"🌸 MASTERED! '{plan['topic']}' is now conquered! You earned a flower in your garden and +50 XP!", "success")
                else:
                    step_labels = {1: 'Understand', 2: 'Practice', 3: 'Reattempt', 4: 'Prove Mastery'}
                    flash(f"✅ Step {step} ({step_labels.get(step, '')}) completed! Keep going!", "success")
        
        elif action == 'new_plan':
            topic = request.form.get('topic', '').strip()
            subject_area = request.form.get('subject_area', 'DBMS').strip()
            mistake_pattern = request.form.get('mistake_pattern', '').strip()
            if topic and mistake_pattern:
                execute_db("""
                    INSERT INTO RECOVERY_PLAN (student_id, topic, subject_area, mistake_pattern)
                    VALUES (%s, %s, %s, %s)
                """, [student_id, topic, subject_area, mistake_pattern])
                flash(f"🔄 Recovery plan started for '{topic}'! Let's fix this together.", "success")
        
        return redirect(url_for('recovery_lab'))
    
    # GET: Load all recovery plans
    plans = query_db("""
        SELECT * FROM RECOVERY_PLAN WHERE student_id = %s ORDER BY created_at DESC
    """, [student_id]) or []
    
    active_plans = [p for p in plans if p['status'] == 'active']
    mastered_plans = [p for p in plans if p['status'] == 'mastered']
    
    # Recovery concepts library — rich content for each step
    recovery_concepts = {
        'SQL Joins & Grouping': {
            'understand': {
                'title': '🔍 Understanding SQL JOINs',
                'content': 'INNER JOIN returns only matching rows. LEFT JOIN returns ALL left-table rows + matching right rows (NULLs for no match). RIGHT JOIN is the mirror. FULL OUTER JOIN gives everything. GROUP BY groups identical values; HAVING filters those groups (WHERE filters before grouping).',
                'analogy': '🧠 Think of INNER JOIN as a Venn diagram intersection, LEFT JOIN as the full left circle + only the overlap.'
            },
            'practice_questions': [
                {'q': 'Which JOIN returns all rows from the left table even with no match?', 'options': ['INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'CROSS JOIN'], 'ans': 1},
                {'q': 'HAVING clause is used to filter:', 'options': ['Individual rows', 'Groups after GROUP BY', 'Tables before JOIN', 'NULL values'], 'ans': 1},
                {'q': 'A CROSS JOIN produces:', 'options': ['Only matched rows', 'Cartesian product', 'NULL-filled rows', 'Union of tables'], 'ans': 1},
            ],
            'reattempt': 'Write a query: Find all students who attempted at least one quiz with score > 70.',
            'mastery_proof': 'Explain: Why would you use LEFT JOIN instead of INNER JOIN? Give a real-world example.'
        },
        'Normalization & Dependencies': {
            'understand': {
                'title': '📐 Normalization Deep Dive',
                'content': '1NF: No repeating groups, atomic values. 2NF: No partial dependencies (non-key attribute fully depends on entire PK). 3NF: No transitive dependencies (A → B → C where B is not a key). BCNF: Every determinant must be a super key.',
                'analogy': '🧠 Think of normalization as Marie Kondo-ing your database — each fact goes exactly where it belongs!'
            },
            'practice_questions': [
                {'q': 'Partial dependency occurs when a non-key attribute depends on:', 'options': ['The full primary key', 'Part of a composite primary key', 'A foreign key', 'A candidate key'], 'ans': 1},
                {'q': '3NF eliminates:', 'options': ['Partial dependencies', 'Transitive dependencies', 'Multivalued dependencies', 'Join dependencies'], 'ans': 1},
                {'q': 'A table in BCNF requires every determinant to be:', 'options': ['A primary key', 'A super key', 'A foreign key', 'A candidate key'], 'ans': 1},
            ],
            'reattempt': 'Given: StudentID → StudentName, CourseID → CourseName, StudentID+CourseID → Grade. Which NF is violated and why?',
            'mastery_proof': 'Design a normalized schema (up to 3NF) for a library that tracks books, borrowers, and loans.'
        }
    }
    
    mastery_rows = get_topic_mastery_map(student_id)
    weak_topics = [(r['topic_name'], r['subject_area']) for r in mastery_rows if r['status'] == 'needs_attention']
    garden = ensure_garden(student_id)
    
    return render_template('recovery_lab.html',
        active_plans=active_plans,
        mastered_plans=mastered_plans,
        recovery_concepts=recovery_concepts,
        weak_topics=weak_topics,
        garden=garden
    )


# -------------------------------------------------------
# DIMENSION 5: TEACH SOMEONE (AJAX endpoint)
# -------------------------------------------------------
@app.route('/student/teach/submit', methods=['POST'])
@login_required('student')
def teach_submit():
    student_id = session['user_id']
    data = request.get_json() or request.form
    topic = str(data.get('topic', '')).strip()
    subject_area = str(data.get('subject_area', 'DBMS')).strip()
    explanation = str(data.get('explanation', '')).strip()
    
    if not topic or not explanation or len(explanation) < 30:
        return jsonify({'success': False, 'error': 'Please write a complete explanation (at least 30 characters).'}), 400
    
    execute_db("""
        INSERT INTO PEER_EXPLANATION (student_id, topic, subject_area, explanation_text, is_clear, xp_awarded)
        VALUES (%s, %s, %s, %s, 1, 40)
    """, [student_id, topic, subject_area, explanation])
    
    execute_db("""
        UPDATE LEARNING_GARDEN SET fruits = fruits + 1, total_xp = total_xp + 40,
        last_updated = CURRENT_TIMESTAMP WHERE student_id = %s
    """, [student_id])
    
    garden = ensure_garden(student_id)
    return jsonify({
        'success': True,
        'message': f"🍎 Amazing! You explained '{topic}' and earned +40 XP!",
        'xp': 40,
        'fruits': garden['fruits']
    })

# ----------------------------------------------------
# ERROR HANDLERS (404 & 500)
# ----------------------------------------------------
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500


if __name__ == '__main__':
    print("==================================================")
    print(" SynaptoPulse DBMS Online Learning Platform Server ")
    print(" Running on http://127.0.0.1:5000 ")
    print("==================================================")
    app.run(debug=True, port=5000)
