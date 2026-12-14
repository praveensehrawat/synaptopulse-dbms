import sqlite3
import os
import re
from config import Config

# Global indicator for mode
USE_MYSQL = False
pymysql_module = None

try:
    import pymysql
    pymysql_module = pymysql
except ImportError:
    try:
        import mysql.connector as pymysql_module
    except ImportError:
        pymysql_module = None

MYSQL_NOTICE_LOGGED = False
_MYSQL_AVAILABLE = None  # None: not checked; True: available; False: offline/fallback

def reset_mysql_check():
    global _MYSQL_AVAILABLE, MYSQL_NOTICE_LOGGED
    _MYSQL_AVAILABLE = None
    MYSQL_NOTICE_LOGGED = False

def get_mysql_connection():
    global MYSQL_NOTICE_LOGGED, _MYSQL_AVAILABLE
    if _MYSQL_AVAILABLE is False:
        return None
    if not pymysql_module:
        _MYSQL_AVAILABLE = False
        return None
    try:
        if hasattr(pymysql_module, 'connect'):
            conn = pymysql_module.connect(
                host=Config.MYSQL_HOST,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                database=Config.MYSQL_DB,
                port=Config.MYSQL_PORT,
                connect_timeout=1,
                autocommit=True
            )
            _MYSQL_AVAILABLE = True
            return conn
    except Exception as e:
        _MYSQL_AVAILABLE = False
        if not MYSQL_NOTICE_LOGGED:
            print(f"[DBMS Notice] Local MySQL server not connected ({e}). Using SQLite engine.")
            MYSQL_NOTICE_LOGGED = True
        return None

def get_sqlite_connection():
    conn = sqlite3.connect(Config.SQLITE_DB)
    conn.row_factory = sqlite3.Row
    return conn

def get_db():
    conn = get_mysql_connection()
    if conn:
        return conn, 'mysql'
    return get_sqlite_connection(), 'sqlite'

def query_db(query, args=(), one=False, commit=False):
    conn, mode = get_db()
    
    # Adjust placeholders if SQLite
    if mode == 'sqlite':
        query = query.replace('%s', '?')
        query = query.replace('AUTO_INCREMENT', 'AUTOINCREMENT')
    
    cur = conn.cursor()
    try:
        cur.execute(query, args)
        if commit:
            if mode == 'sqlite':
                conn.commit()
            last_id = getattr(cur, 'lastrowid', None)
            conn.close()
            return last_id
            
        if mode == 'mysql':
            columns = [desc[0] for desc in cur.description] if cur.description else []
            rows = cur.fetchall()
            dict_rows = [dict(zip(columns, row)) for row in rows]
            conn.close()
            return (dict_rows[0] if dict_rows else None) if one else dict_rows
        else:
            rows = cur.fetchall()
            dict_rows = [dict(row) for row in rows]
            conn.close()
            return (dict_rows[0] if dict_rows else None) if one else dict_rows
    except Exception as e:
        print(f"[Database Error] Query failed: {query} | Error: {e}")
        conn.close()
        raise e

def execute_db(query, args=()):
    return query_db(query, args, commit=True)

def init_db():
    """Initializes the database schema and seeds initial data."""
    reset_mysql_check()
    conn, mode = get_db()
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    seed_path = os.path.join(os.path.dirname(__file__), 'seed.sql')
    
    print(f"Initializing SynaptoPulse Database using engine: [{mode.upper()}]...")
    
    if mode == 'mysql':
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        with open(seed_path, 'r', encoding='utf-8') as f:
            seed_sql = f.read()
            
        cur = conn.cursor()
        for statement in schema_sql.split(';'):
            stmt_lines = [line for line in statement.splitlines() if not line.strip().startswith('--')]
            stmt = '\n'.join(stmt_lines).strip()
            if stmt:
                try:
                    cur.execute(stmt)
                except Exception as e:
                    print(f"[MySQL Schema Warning] {e}")
        for statement in seed_sql.split(';'):
            stmt_lines = [line for line in statement.splitlines() if not line.strip().startswith('--')]
            stmt = '\n'.join(stmt_lines).strip()
            if stmt:
                try:
                    cur.execute(stmt)
                except Exception as e:
                    print(f"[MySQL Seed Warning] {e}")
        conn.close()
        print("MySQL database initialization completed successfully.")
    else:
        # SQLite execution with compatibility adjustments
        cur = conn.cursor()
        
        sqlite_schema = """
        DROP TABLE IF EXISTS PEER_EXPLANATION;
        DROP TABLE IF EXISTS RECOVERY_PLAN;
        DROP TABLE IF EXISTS LEARNING_GARDEN;
        DROP TABLE IF EXISTS TOPIC_MASTERY;
        DROP TABLE IF EXISTS GROUP_MESSAGE;
        DROP TABLE IF EXISTS GROUP_MEMBER;
        DROP TABLE IF EXISTS STUDY_GROUP;
        DROP TABLE IF EXISTS STUDENT_BADGE;
        DROP TABLE IF EXISTS BADGE;
        DROP TABLE IF EXISTS STREAK;
        DROP TABLE IF EXISTS RESULT;
        DROP TABLE IF EXISTS QUESTION;
        DROP TABLE IF EXISTS QUIZ;
        DROP TABLE IF EXISTS MATERIAL;
        DROP TABLE IF EXISTS REPORTED_CONTENT;
        DROP TABLE IF EXISTS ENROLLMENT;
        DROP TABLE IF EXISTS COURSE;
        DROP TABLE IF EXISTS ADMIN;
        DROP TABLE IF EXISTS INSTRUCTOR;
        DROP TABLE IF EXISTS STUDENT;

        CREATE TABLE STUDENT (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE INSTRUCTOR (
            instructor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE ADMIN (
            admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE COURSE (
            course_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL,
            description TEXT NOT NULL,
            instructor_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (instructor_id) REFERENCES INSTRUCTOR(instructor_id) ON DELETE CASCADE
        );

        CREATE TABLE ENROLLMENT (
            enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            enrollment_date DATE DEFAULT (DATE('now')),
            completion_percentage INTEGER DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES COURSE(course_id) ON DELETE CASCADE,
            UNIQUE(student_id, course_id)
        );

        CREATE TABLE MATERIAL (
            material_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            material_type TEXT NOT NULL DEFAULT 'notes',
            file_url TEXT NOT NULL,
            uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (course_id) REFERENCES COURSE(course_id) ON DELETE CASCADE
        );

        CREATE TABLE QUIZ (
            quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            quiz_name TEXT NOT NULL,
            pass_mark INTEGER DEFAULT 50,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (course_id) REFERENCES COURSE(course_id) ON DELETE CASCADE
        );

        CREATE TABLE QUESTION (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            topic TEXT DEFAULT 'General DBMS',
            FOREIGN KEY (quiz_id) REFERENCES QUIZ(quiz_id) ON DELETE CASCADE
        );

        CREATE TABLE RESULT (
            result_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            attempted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE,
            FOREIGN KEY (quiz_id) REFERENCES QUIZ(quiz_id) ON DELETE CASCADE
        );

        CREATE TABLE REPORTED_CONTENT (
            report_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            reported_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES COURSE(course_id) ON DELETE CASCADE
        );

        CREATE TABLE STREAK (
            streak_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL UNIQUE,
            current_streak INTEGER DEFAULT 1,
            max_streak INTEGER DEFAULT 1,
            last_active_date DATE DEFAULT (DATE('now')),
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE
        );

        CREATE TABLE BADGE (
            badge_id INTEGER PRIMARY KEY AUTOINCREMENT,
            badge_name TEXT NOT NULL,
            description TEXT NOT NULL,
            icon TEXT NOT NULL,
            criteria_type TEXT NOT NULL
        );

        CREATE TABLE STUDENT_BADGE (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            badge_id INTEGER NOT NULL,
            earned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE,
            FOREIGN KEY (badge_id) REFERENCES BADGE(badge_id) ON DELETE CASCADE,
            UNIQUE(student_id, badge_id)
        );

        CREATE TABLE STUDY_GROUP (
            group_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            group_name TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (course_id) REFERENCES COURSE(course_id) ON DELETE CASCADE
        );

        CREATE TABLE GROUP_MEMBER (
            member_id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES STUDY_GROUP(group_id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE,
            UNIQUE(group_id, student_id)
        );

        CREATE TABLE GROUP_MESSAGE (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            message_text TEXT NOT NULL,
            posted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES STUDY_GROUP(group_id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE
        );

        CREATE TABLE TOPIC_MASTERY (
            mastery_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            topic_name TEXT NOT NULL,
            subject_area TEXT NOT NULL DEFAULT 'DBMS',
            status TEXT NOT NULL DEFAULT 'not_explored',
            xp_earned INTEGER DEFAULT 0,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE,
            UNIQUE(student_id, topic_name)
        );

        CREATE TABLE LEARNING_GARDEN (
            garden_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL UNIQUE,
            seeds INTEGER DEFAULT 0,
            leaves INTEGER DEFAULT 0,
            flowers INTEGER DEFAULT 0,
            trees INTEGER DEFAULT 0,
            fruits INTEGER DEFAULT 0,
            total_xp INTEGER DEFAULT 0,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE
        );

        CREATE TABLE RECOVERY_PLAN (
            plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            subject_area TEXT DEFAULT 'DBMS',
            mistake_pattern TEXT NOT NULL,
            step1_done INTEGER DEFAULT 0,
            step2_done INTEGER DEFAULT 0,
            step3_done INTEGER DEFAULT 0,
            step4_done INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE
        );

        CREATE TABLE PEER_EXPLANATION (
            explanation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            subject_area TEXT DEFAULT 'DBMS',
            explanation_text TEXT NOT NULL,
            is_clear INTEGER DEFAULT 0,
            xp_awarded INTEGER DEFAULT 0,
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES STUDENT(student_id) ON DELETE CASCADE
        );
        """
        
        cur.executescript(sqlite_schema)
        
        # Dynamically generate correct password hashes
        from werkzeug.security import generate_password_hash
        user_pw = generate_password_hash('password123')
        admin_pw = generate_password_hash('admin123')

        cur.execute("INSERT INTO ADMIN (admin_id, name, email, password) VALUES (1, 'System Admin', 'admin@synaptopulse.com', ?)", [admin_pw])
        
        cur.execute("INSERT INTO INSTRUCTOR (instructor_id, name, email, password) VALUES (1, 'Dr. Alan Turing', 'alan@synaptopulse.com', ?)", [user_pw])
        cur.execute("INSERT INTO INSTRUCTOR (instructor_id, name, email, password) VALUES (2, 'Prof. Margaret Hamilton', 'margaret@synaptopulse.com', ?)", [user_pw])
        
        cur.execute("INSERT INTO STUDENT (student_id, name, email, password) VALUES (1, 'Alex Mercer', 'alex@student.com', ?)", [user_pw])
        cur.execute("INSERT INTO STUDENT (student_id, name, email, password) VALUES (2, 'Sophia Chen', 'sophia@student.com', ?)", [user_pw])
        cur.execute("INSERT INTO STUDENT (student_id, name, email, password) VALUES (3, 'Rohan Verma', 'rohan@student.com', ?)", [user_pw])

        sqlite_seed_rest = """
        INSERT INTO COURSE (course_id, course_name, description, instructor_id) VALUES
        (1, 'Database Management Systems & SQL Masterclass', 'Comprehensive deep-dive into Relational Databases, ER Diagrams, Normalization (1NF to BCNF), SQL Joins, Indexing, and ACID Transactions.', 1),
        (2, 'Full-Stack Web Development with Flask & Python', 'Master modern web applications building REST APIs, Session Management, Jinja2 Templating, and database integrations from scratch.', 2),
        (3, 'Data Structures & Algorithms in Practice', 'Essential algorithms, trees, graphs, dynamic programming, and time-complexity optimization strategies for technical interviews.', 1);

        INSERT INTO MATERIAL (material_id, course_id, title, material_type, file_url) VALUES
        (1, 1, 'Module 1: Introduction to Relational Databases & ER Modeling', 'notes', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
        (2, 1, 'Video Lecture: SQL Join Queries & Indexing Explained', 'video', 'https://www.youtube.com/embed/dQw4w9WgXcQ'),
        (3, 1, 'DBMS Cheat Sheet & Normalization Reference Guide', 'pdf', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
        (4, 2, 'Flask Architecture & Application Structure Guide', 'notes', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
        (5, 2, 'Video Lecture: Building RESTful APIs with Flask', 'video', 'https://www.youtube.com/embed/dQw4w9WgXcQ');

        INSERT INTO QUIZ (quiz_id, course_id, quiz_name, pass_mark) VALUES
        (1, 1, 'DBMS Basics & SQL Fundamentals Quiz', 60),
        (2, 1, 'Relational Algebra & Normalization Test', 70),
        (3, 2, 'Flask Routing & HTTP Verbs Checkpoint', 50);

        INSERT INTO QUESTION (question_id, quiz_id, question, option_a, option_b, option_c, option_d, correct_answer, topic) VALUES
        (1, 1, 'Which of the following SQL clauses is used to filter records after aggregation?', 'WHERE', 'HAVING', 'GROUP BY', 'ORDER BY', 'B', 'SQL Joins & Grouping'),
        (2, 1, 'In Relational Algebra, which operation selects tuples that satisfy a given predicate?', 'Projection (π)', 'Selection (σ)', 'Cartesian Product (×)', 'Join (⋈)', 'B', 'Relational Algebra'),
        (3, 1, 'What does the "A" in ACID database properties stand for?', 'Automated', 'Atomicity', 'Asynchronous', 'Authority', 'B', 'ACID Transactions'),
        (4, 1, 'Which key uniquely identifies a record in a relational database table?', 'Foreign Key', 'Composite Key', 'Primary Key', 'Candidate Key', 'C', 'Relational Keys'),
        (5, 2, 'A table is in 2NF if it is in 1NF and has no ____ dependencies.', 'Partial', 'Transitive', 'Multivalued', 'Cyclic', 'A', 'Normalization & Dependencies'),
        (6, 2, 'Which normal form eliminates transitive dependencies?', '1NF', '2NF', '3NF', 'BCNF', 'C', 'Normalization & Dependencies'),
        (7, 3, 'In Flask, which decorator is used to bind a function to a URL route?', '@app.route()', '@app.bind()', '@app.listen()', '@app.connect()', 'A', 'Flask Web Routing'),
        (8, 3, 'Which HTTP method is typically used to create a new resource on a server?', 'GET', 'POST', 'PUT', 'DELETE', 'B', 'HTTP & REST APIs');

        INSERT INTO ENROLLMENT (enrollment_id, student_id, course_id, completion_percentage) VALUES
        (1, 1, 1, 75),
        (2, 1, 2, 40),
        (3, 2, 1, 100),
        (4, 3, 3, 20);

        INSERT INTO RESULT (result_id, student_id, quiz_id, score, total_questions, percentage) VALUES
        (1, 1, 1, 3, 4, 75.00),
        (2, 2, 1, 4, 4, 100.00),
        (3, 1, 2, 1, 2, 50.00);

        INSERT INTO REPORTED_CONTENT (report_id, student_id, course_id, reason, status) VALUES
        (1, 3, 3, 'Video link timing issue in section 2', 'pending');

        INSERT INTO STREAK (streak_id, student_id, current_streak, max_streak, last_active_date) VALUES
        (1, 1, 7, 12, DATE('now')),
        (2, 2, 4, 8, DATE('now')),
        (3, 3, 1, 3, DATE('now'));

        INSERT INTO BADGE (badge_id, badge_name, description, icon, criteria_type) VALUES
        (1, '7-Day Streak', 'Logged in and engaged in learning for 7 consecutive days!', 'fa-fire', 'streak_7'),
        (2, 'Quiz Master', 'Achieved a perfect 100% score on a course evaluation quiz!', 'fa-trophy', 'quiz_100'),
        (3, 'Course Finisher', 'Reached 100% completion in an enrolled course!', 'fa-graduation-cap', 'course_100'),
        (4, 'Knowledge Seeker', 'Enrolled in 2 or more active courses to broaden horizons!', 'fa-book-open', 'enroll_2'),
        (5, 'First Step', 'Completed registration and began the learning journey!', 'fa-seedling', 'welcome');

        INSERT INTO STUDENT_BADGE (id, student_id, badge_id) VALUES
        (1, 1, 1),
        (2, 1, 4),
        (3, 1, 5),
        (4, 2, 2),
        (5, 2, 3);

        INSERT INTO STUDY_GROUP (group_id, course_id, group_name, description) VALUES
        (1, 1, 'DBMS & SQL Study Circle', 'Discuss SQL join queries, ER modeling, and normalization techniques together.'),
        (2, 2, 'Flask Builders Guild', 'Collaborate on Flask REST APIs, Jinja templates, and web development projects.');

        INSERT INTO GROUP_MEMBER (member_id, group_id, student_id) VALUES
        (1, 1, 1),
        (2, 1, 2),
        (3, 2, 1);

        INSERT INTO GROUP_MESSAGE (message_id, group_id, student_id, message_text) VALUES
        (1, 1, 2, 'Hey everyone! Does anyone have a quick summary of BCNF vs 3NF?'),
        (2, 1, 1, 'Sure Sophia! BCNF eliminates all transitive functional dependencies where X is not a super key. Check out Module 1 notes!'),
        (3, 2, 1, 'Super excited to build web APIs with Flask!');

        INSERT INTO TOPIC_MASTERY (mastery_id, student_id, topic_name, subject_area, status, xp_earned) VALUES
        (1, 1, 'SQL Joins & Grouping', 'DBMS', 'needs_attention', 30),
        (2, 1, 'Normalization & Dependencies', 'DBMS', 'needs_attention', 25),
        (3, 1, 'ACID Transactions', 'DBMS', 'learning', 60),
        (4, 1, 'Relational Keys', 'DBMS', 'mastered', 100),
        (5, 1, 'Relational Algebra', 'DBMS', 'learning', 55),
        (6, 1, 'Flask Web Routing', 'Web Dev', 'learning', 45),
        (7, 1, 'HTTP & REST APIs', 'Web Dev', 'not_explored', 0),
        (8, 1, 'Arrays & Sorting', 'DSA', 'not_explored', 0),
        (9, 1, 'Trees & Graphs', 'DSA', 'not_explored', 0),
        (10, 1, 'Process Scheduling', 'OS', 'not_explored', 0),
        (11, 1, 'TCP/IP & Networking', 'CN', 'not_explored', 0),
        (12, 1, 'OOP Principles', 'OOP', 'not_explored', 0);

        INSERT INTO LEARNING_GARDEN (garden_id, student_id, seeds, leaves, flowers, trees, fruits, total_xp) VALUES
        (1, 1, 8, 5, 3, 1, 2, 315),
        (2, 2, 12, 9, 6, 2, 1, 480),
        (3, 3, 3, 1, 0, 0, 0, 60);

        INSERT INTO RECOVERY_PLAN (plan_id, student_id, topic, subject_area, mistake_pattern, step1_done, step2_done, step3_done, step4_done, status) VALUES
        (1, 1, 'SQL Joins & Grouping', 'DBMS', 'Confused INNER JOIN vs LEFT JOIN — missing rows in result sets', 1, 0, 0, 0, 'active'),
        (2, 1, 'Normalization & Dependencies', 'DBMS', 'Partial dependency identification — selected wrong normal form', 0, 0, 0, 0, 'active');
        """
        cur.executescript(sqlite_seed_rest)
        conn.commit()
        conn.close()
        print("SQLite database fallback initialized and seeded successfully.")
