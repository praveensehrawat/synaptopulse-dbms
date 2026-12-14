import unittest
from app import app
from db import init_db, query_db

class TestAllProjectPortions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-suite-key'
        init_db()

    def setUp(self):
        self.client = app.test_client()

    # ----------------------------------------------------
    # 1. GUEST / PUBLIC PORTIONS
    # ----------------------------------------------------
    def test_guest_pages(self):
        # Home
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        
        # Login page
        res = self.client.get('/login')
        self.assertEqual(res.status_code, 200)

        # Register page
        res = self.client.get('/register')
        self.assertEqual(res.status_code, 200)

        # API Stats
        res = self.client.get('/api/stats')
        self.assertEqual(res.status_code, 200)
        self.assertIn('courses', res.get_json())

        # API Daily Challenge GET
        res = self.client.get('/api/daily_challenge')
        self.assertEqual(res.status_code, 200)
        self.assertIn('question', res.get_json())

        # API Daily Challenge POST
        res = self.client.post('/api/daily_challenge', json={'challenge_id': 1, 'selected_index': 2})
        self.assertEqual(res.status_code, 200)

        # API Chatbot POST
        res = self.client.post('/api/chatbot', json={'message': 'hello', 'personality': 'mentor'})
        self.assertEqual(res.status_code, 200)
        self.assertIn('reply', res.get_json())

        # Unauthorized access redirects to login
        res = self.client.get('/student/dashboard')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login', res.location)

        res = self.client.get('/instructor/dashboard')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login', res.location)

        res = self.client.get('/admin/dashboard')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login', res.location)

    # ----------------------------------------------------
    # 2. STUDENT PORTIONS
    # ----------------------------------------------------
    def test_student_pages_and_actions(self):
        with self.client as c:
            login_res = c.post('/login', data={
                'email': 'alex@student.com',
                'password': 'password123',
                'role': 'student'
            }, follow_redirects=True)
            self.assertEqual(login_res.status_code, 200)

            # Student Dashboard
            res = c.get('/student/dashboard')
            self.assertEqual(res.status_code, 200)

            # Student Learning DNA
            res = c.get('/student/learning_dna')
            self.assertEqual(res.status_code, 200)

            # Student Compass
            res = c.get('/student/compass')
            self.assertEqual(res.status_code, 200)

            # Student Skill Map
            res = c.get('/student/skill_map')
            self.assertEqual(res.status_code, 200)

            # Student Learning Mirror
            res = c.get('/student/mirror')
            self.assertEqual(res.status_code, 200)

            # Student Recovery Lab
            res = c.get('/student/recovery')
            self.assertEqual(res.status_code, 200)

            # Study Groups List
            res = c.get('/study_groups')
            self.assertEqual(res.status_code, 200)

            # Study Group View (Valid ID 1)
            res = c.get('/study_group/1')
            self.assertEqual(res.status_code, 200)

            # Post to Study Group
            res = c.post('/study_group/post/1', data={'message_text': 'All good here!'}, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Join Study Group
            res = c.post('/study_group/join/2', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Course View (Valid ID 1)
            res = c.get('/course/1')
            self.assertEqual(res.status_code, 200)

            # Enroll in Course (Course 3)
            res = c.post('/enroll/3', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Take Quiz (Quiz 1)
            res = c.get('/quiz/1')
            self.assertEqual(res.status_code, 200)

            # Submit Quiz Answers
            res = c.post('/quiz/1', data={'q_1': 'B', 'q_2': 'B'}, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Report Content
            res = c.post('/report_content/1', data={'reason': 'Audio is too quiet in minute 4'}, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Teach Someone Submission (AJAX)
            res = c.post('/student/teach/submit', json={
                'topic': 'SQL Joins & Grouping',
                'subject_area': 'DBMS',
                'explanation': 'An INNER JOIN matches records present in both tables where the foreign key equals primary key.'
            })
            self.assertEqual(res.status_code, 200)
            self.assertTrue(res.get_json()['success'])

            # Recovery Lab Step Completion
            res = c.post('/student/recovery', data={
                'action': 'complete_step',
                'plan_id': 1,
                'step': 2
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Role restriction: Student cannot access instructor or admin dashboard
            res = c.get('/instructor/dashboard', follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Access denied', res.data)

            res = c.get('/admin/dashboard', follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Access denied', res.data)

    # ----------------------------------------------------
    # 3. INSTRUCTOR PORTIONS
    # ----------------------------------------------------
    def test_instructor_pages_and_actions(self):
        with self.client as c:
            login_res = c.post('/login', data={
                'email': 'alan@synaptopulse.com',
                'password': 'password123',
                'role': 'instructor'
            }, follow_redirects=True)
            self.assertEqual(login_res.status_code, 200)

            # Instructor Dashboard
            res = c.get('/instructor/dashboard')
            self.assertEqual(res.status_code, 200)

            # Create new course
            res = c.post('/instructor/course/create', data={
                'course_name': 'Automated Test Course',
                'description': 'Description for automated testing'
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            course = query_db("SELECT * FROM COURSE WHERE course_name = %s", ['Automated Test Course'], one=True)
            self.assertIsNotNone(course)
            cid = course['course_id']

            # Add Material
            res = c.post(f'/instructor/material/add/{cid}', data={
                'title': 'Test Material',
                'material_type': 'notes',
                'file_url': 'https://example.com/test.pdf'
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Create Quiz
            res = c.post(f'/instructor/quiz/create/{cid}', data={
                'quiz_name': 'Test Quiz 1',
                'pass_mark': 60,
                'question[]': ['Sample question?'],
                'option_a[]': ['Ans A'],
                'option_b[]': ['Ans B'],
                'option_c[]': ['Ans C'],
                'option_d[]': ['Ans D'],
                'correct_answer[]': ['A'],
                'topic[]': ['General DBMS']
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Delete course
            res = c.post(f'/instructor/course/delete/{cid}', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Role restriction: Instructor cannot access admin dashboard
            res = c.get('/admin/dashboard', follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Access denied', res.data)

    # ----------------------------------------------------
    # 4. ADMIN PORTIONS
    # ----------------------------------------------------
    def test_admin_pages_and_actions(self):
        with self.client as c:
            login_res = c.post('/login', data={
                'email': 'admin@synaptopulse.com',
                'password': 'admin123',
                'role': 'admin'
            }, follow_redirects=True)
            self.assertEqual(login_res.status_code, 200)

            # Admin Dashboard
            res = c.get('/admin/dashboard')
            self.assertEqual(res.status_code, 200)

            # Resolve report (Report 1)
            res = c.post('/admin/report/resolve/1', follow_redirects=True)
            self.assertEqual(res.status_code, 200)

    # ----------------------------------------------------
    # 5. EDGE CASES & ERROR RESILIENCE
    # ----------------------------------------------------
    def test_edge_cases(self):
        with self.client as c:
            # Non-existent course
            c.post('/login', data={'email': 'alex@student.com', 'password': 'password123', 'role': 'student'})
            res = c.get('/course/99999', follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Course not found', res.data)

            # Non-existent quiz
            res = c.get('/quiz/99999', follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Quiz not found', res.data)

            # Non-existent study group
            res = c.get('/study_group/99999', follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Study group not found', res.data)

            # Custom 404 error page test
            res = c.get('/some-nonexistent-url-that-does-not-exist')
            self.assertEqual(res.status_code, 404)
            self.assertIn(b'Destination Not Found in Schema', res.data)

if __name__ == '__main__':
    unittest.main()
