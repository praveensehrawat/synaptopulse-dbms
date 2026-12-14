-- ===================================================
-- SynaptoPulse - Online Learning Platform Database Seed Data
-- Enhanced Sample Data for 6 Advanced Feature Modules
-- ===================================================

USE synaptopulse_db;

-- Clear existing data in reverse dependency order
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE PEER_EXPLANATION;
TRUNCATE TABLE RECOVERY_PLAN;
TRUNCATE TABLE LEARNING_GARDEN;
TRUNCATE TABLE TOPIC_MASTERY;
TRUNCATE TABLE GROUP_MESSAGE;
TRUNCATE TABLE GROUP_MEMBER;
TRUNCATE TABLE STUDY_GROUP;
TRUNCATE TABLE STUDENT_BADGE;
TRUNCATE TABLE BADGE;
TRUNCATE TABLE STREAK;
TRUNCATE TABLE RESULT;
TRUNCATE TABLE QUESTION;
TRUNCATE TABLE QUIZ;
TRUNCATE TABLE MATERIAL;
TRUNCATE TABLE REPORTED_CONTENT;
TRUNCATE TABLE ENROLLMENT;
TRUNCATE TABLE COURSE;
TRUNCATE TABLE ADMIN;
TRUNCATE TABLE INSTRUCTOR;
TRUNCATE TABLE STUDENT;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. Seed ADMIN
INSERT INTO ADMIN (admin_id, name, email, password) VALUES
(1, 'System Admin', 'admin@synaptopulse.com', 'scrypt:32768:8:1$x1bFzqHSeS2vOvIe$a2fd0167a90f29f68bece61628283fcbedeab413f800b75c218eeb1d0bed059db78e91db3f8a57afa936ed5f9a7826afab99dcd55ee84823f750697660e271eb');

-- 2. Seed INSTRUCTORS
INSERT INTO INSTRUCTOR (instructor_id, name, email, password) VALUES
(1, 'Dr. Alan Turing', 'alan@synaptopulse.com', 'scrypt:32768:8:1$ZpoRGFhT0kAll8wt$3e8ef24132564b6b3c432cca3b979f5b506d46d9114021621bf3e9d05eb75851955d84d591538c4d41988f82bbe1e8be6b6846e69b557e375f0f91b5d13001e2'),
(2, 'Prof. Margaret Hamilton', 'margaret@synaptopulse.com', 'scrypt:32768:8:1$ZpoRGFhT0kAll8wt$3e8ef24132564b6b3c432cca3b979f5b506d46d9114021621bf3e9d05eb75851955d84d591538c4d41988f82bbe1e8be6b6846e69b557e375f0f91b5d13001e2');

-- 3. Seed STUDENTS
INSERT INTO STUDENT (student_id, name, email, password) VALUES
(1, 'Alex Mercer', 'alex@student.com', 'scrypt:32768:8:1$ZpoRGFhT0kAll8wt$3e8ef24132564b6b3c432cca3b979f5b506d46d9114021621bf3e9d05eb75851955d84d591538c4d41988f82bbe1e8be6b6846e69b557e375f0f91b5d13001e2'),
(2, 'Sophia Chen', 'sophia@student.com', 'scrypt:32768:8:1$ZpoRGFhT0kAll8wt$3e8ef24132564b6b3c432cca3b979f5b506d46d9114021621bf3e9d05eb75851955d84d591538c4d41988f82bbe1e8be6b6846e69b557e375f0f91b5d13001e2'),
(3, 'Rohan Verma', 'rohan@student.com', 'scrypt:32768:8:1$ZpoRGFhT0kAll8wt$3e8ef24132564b6b3c432cca3b979f5b506d46d9114021621bf3e9d05eb75851955d84d591538c4d41988f82bbe1e8be6b6846e69b557e375f0f91b5d13001e2');

-- 4. Seed COURSES
INSERT INTO COURSE (course_id, course_name, description, instructor_id) VALUES
(1, 'Database Management Systems & SQL Masterclass', 'Comprehensive deep-dive into Relational Databases, ER Diagrams, Normalization (1NF to BCNF), SQL Joins, Indexing, and ACID Transactions.', 1),
(2, 'Full-Stack Web Development with Flask & Python', 'Master modern web applications building REST APIs, Session Management, Jinja2 Templating, and database integrations from scratch.', 2),
(3, 'Data Structures & Algorithms in Practice', 'Essential algorithms, trees, graphs, dynamic programming, and time-complexity optimization strategies for technical interviews.', 1);

-- 5. Seed MATERIALS
INSERT INTO MATERIAL (material_id, course_id, title, material_type, file_url) VALUES
(1, 1, 'Module 1: Introduction to Relational Databases & ER Modeling', 'notes', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
(2, 1, 'Video Lecture: SQL Join Queries & Indexing Explained', 'video', 'https://www.youtube.com/embed/dQw4w9WgXcQ'),
(3, 1, 'DBMS Cheat Sheet & Normalization Reference Guide', 'pdf', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
(4, 2, 'Flask Architecture & Application Structure Guide', 'notes', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
(5, 2, 'Video Lecture: Building RESTful APIs with Flask', 'video', 'https://www.youtube.com/embed/dQw4w9WgXcQ');

-- 6. Seed QUIZZES
INSERT INTO QUIZ (quiz_id, course_id, quiz_name, pass_mark) VALUES
(1, 1, 'DBMS Basics & SQL Fundamentals Quiz', 60),
(2, 1, 'Relational Algebra & Normalization Test', 70),
(3, 2, 'Flask Routing & HTTP Verbs Checkpoint', 50);

-- 7. Seed QUESTIONS (With Explicit Topic Tags)
INSERT INTO QUESTION (question_id, quiz_id, question, option_a, option_b, option_c, option_d, correct_answer, topic) VALUES
(1, 1, 'Which of the following SQL clauses is used to filter records after aggregation?', 'WHERE', 'HAVING', 'GROUP BY', 'ORDER BY', 'B', 'SQL Joins & Grouping'),
(2, 1, 'In Relational Algebra, which operation selects tuples that satisfy a given predicate?', 'Projection (π)', 'Selection (σ)', 'Cartesian Product (×)', 'Join (⋈)', 'B', 'Relational Algebra'),
(3, 1, 'What does the "A" in ACID database properties stand for?', 'Automated', 'Atomicity', 'Asynchronous', 'Authority', 'B', 'ACID Transactions'),
(4, 1, 'Which key uniquely identifies a record in a relational database table?', 'Foreign Key', 'Composite Key', 'Primary Key', 'Candidate Key', 'C', 'Relational Keys'),
(5, 2, 'A table is in 2NF if it is in 1NF and has no ____ dependencies.', 'Partial', 'Transitive', 'Multivalued', 'Cyclic', 'A', 'Normalization & Dependencies'),
(6, 2, 'Which normal form eliminates transitive dependencies?', '1NF', '2NF', '3NF', 'BCNF', 'C', 'Normalization & Dependencies'),
(7, 3, 'In Flask, which decorator is used to bind a function to a URL route?', '@app.route()', '@app.bind()', '@app.listen()', '@app.connect()', 'A', 'Flask Web Routing'),
(8, 3, 'Which HTTP method is typically used to create a new resource on a server?', 'GET', 'POST', 'PUT', 'DELETE', 'B', 'HTTP & REST APIs');

-- 8. Seed ENROLLMENTS
INSERT INTO ENROLLMENT (enrollment_id, student_id, course_id, completion_percentage) VALUES
(1, 1, 1, 75),
(2, 1, 2, 40),
(3, 2, 1, 100),
(4, 3, 3, 20);

-- 9. Seed RESULTS
INSERT INTO RESULT (result_id, student_id, quiz_id, score, total_questions, percentage) VALUES
(1, 1, 1, 3, 4, 75.00),
(2, 2, 1, 4, 4, 100.00),
(3, 1, 2, 1, 2, 50.00);

-- 10. Seed REPORTED_CONTENT
INSERT INTO REPORTED_CONTENT (report_id, student_id, course_id, reason, status) VALUES
(1, 3, 3, 'Video link timing issue in section 2', 'pending');

-- 11. Seed STREAKS
INSERT INTO STREAK (streak_id, student_id, current_streak, max_streak, last_active_date) VALUES
(1, 1, 7, 12, CURRENT_DATE),
(2, 2, 4, 8, CURRENT_DATE),
(3, 3, 1, 3, CURRENT_DATE);

-- 12. Seed BADGES
INSERT INTO BADGE (badge_id, badge_name, description, icon, criteria_type) VALUES
(1, '7-Day Streak', 'Logged in and engaged in learning for 7 consecutive days!', 'fa-fire', 'streak_7'),
(2, 'Quiz Master', 'Achieved a perfect 100% score on a course evaluation quiz!', 'fa-trophy', 'quiz_100'),
(3, 'Course Finisher', 'Reached 100% completion in an enrolled course!', 'fa-graduation-cap', 'course_100'),
(4, 'Knowledge Seeker', 'Enrolled in 2 or more active courses to broaden horizons!', 'fa-book-open', 'enroll_2'),
(5, 'First Step', 'Completed registration and began the learning journey!', 'fa-seedling', 'welcome');

-- 13. Seed STUDENT_BADGES
INSERT INTO STUDENT_BADGE (id, student_id, badge_id) VALUES
(1, 1, 1), -- Alex: 7-Day Streak
(2, 1, 4), -- Alex: Knowledge Seeker
(3, 1, 5), -- Alex: First Step
(4, 2, 2), -- Sophia: Quiz Master
(5, 2, 3); -- Sophia: Course Finisher

-- 14. Seed STUDY_GROUPS
INSERT INTO STUDY_GROUP (group_id, course_id, group_name, description) VALUES
(1, 1, 'DBMS & SQL Study Circle', 'Discuss SQL join queries, ER modeling, and normalization techniques together.'),
(2, 2, 'Flask Builders Guild', 'Collaborate on Flask REST APIs, Jinja templates, and web development projects.');

-- 15. Seed GROUP_MEMBERS
INSERT INTO GROUP_MEMBER (member_id, group_id, student_id) VALUES
(1, 1, 1),
(2, 1, 2),
(3, 2, 1);

-- 16. Seed GROUP_MESSAGES
INSERT INTO GROUP_MESSAGE (message_id, group_id, student_id, message_text) VALUES
(1, 1, 2, 'Hey everyone! Does anyone have a quick summary of BCNF vs 3NF?'),
(2, 1, 1, 'Sure Sophia! BCNF eliminates all transitive functional dependencies where X is not a super key. Check out Module 1 notes!'),
(3, 2, 1, 'Super excited to build web APIs with Flask!');

-- 17. Seed TOPIC_MASTERY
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

-- 18. Seed LEARNING_GARDEN
INSERT INTO LEARNING_GARDEN (garden_id, student_id, seeds, leaves, flowers, trees, fruits, total_xp) VALUES
(1, 1, 8, 5, 3, 1, 2, 315),
(2, 2, 12, 9, 6, 2, 1, 480),
(3, 3, 3, 1, 0, 0, 0, 60);

-- 19. Seed RECOVERY_PLAN
INSERT INTO RECOVERY_PLAN (plan_id, student_id, topic, subject_area, mistake_pattern, step1_done, step2_done, step3_done, step4_done, status) VALUES
(1, 1, 'SQL Joins & Grouping', 'DBMS', 'Confused INNER JOIN vs LEFT JOIN — missing rows in result sets', 1, 0, 0, 0, 'active'),
(2, 1, 'Normalization & Dependencies', 'DBMS', 'Partial dependency identification — selected wrong normal form', 0, 0, 0, 0, 'active');
