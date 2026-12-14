import unittest
from app import app
from db import init_db, query_db

class ComprehensiveSynaptoPulseE2ETest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        print("\n=======================================================")
        print(" STARTING COMPREHENSIVE END-TO-END VERIFICATION SUITE ")
        print("=======================================================")
        init_db()

    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret-key'
        self.client = app.test_client()

    # ---------------------------------------------------------
    # PHASE 1: PUBLIC LANDING & API STATS
    # ---------------------------------------------------------
    def test_phase_1_public_landing_and_stats(self):
        print("Testing Phase 1: Public Landing Page & Stats API...")
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'SynaptoPulse', res.data)

        api_res = self.client.get('/api/stats')
        self.assertEqual(api_res.status_code, 200)
        data = api_res.get_json()
        self.assertIn('students', data)
        self.assertIn('courses', data)
        print("  -> Phase 1 Passed Successfully!")

    # ---------------------------------------------------------
    # PHASE 2: REGISTRATION & LOGIN SYSTEM
    # ---------------------------------------------------------
    def test_phase_2_registration_and_auth(self):
        print("Testing Phase 2: Registration & Role Authentication...")
        reg_student = self.client.post('/register', data={
            'name': 'New Test Student',
            'email': 'newstudent@test.com',
            'password': 'password123',
            'role': 'student'
        }, follow_redirects=True)
        self.assertEqual(reg_student.status_code, 200)
        self.assertIn(b'Registration successful', reg_student.data)

        dup_res = self.client.post('/register', data={
            'name': 'Duplicate User',
            'email': 'newstudent@test.com',
            'password': 'password123',
            'role': 'student'
        }, follow_redirects=True)
        self.assertIn(b'already registered', dup_res.data)
        print("  -> Phase 2 Passed Successfully!")

    # ---------------------------------------------------------
    # PHASE 3: INSTRUCTOR MODULE
    # ---------------------------------------------------------
    def test_phase_3_instructor_module(self):
        print("Testing Phase 3: Instructor Course, Material & Quiz Creation...")
        with self.client as c:
            login_res = c.post('/login', data={
                'email': 'alan@synaptopulse.com',
                'password': 'password123',
                'role': 'instructor'
            }, follow_redirects=True)
            self.assertEqual(login_res.status_code, 200)

            create_course_res = c.post('/instructor/course/create', data={
                'course_name': 'Cloud Native Architecture 101',
                'description': 'Learn Docker, Kubernetes, and Microservices design patterns.'
            }, follow_redirects=True)
            self.assertEqual(create_course_res.status_code, 200)

            new_course = query_db("SELECT * FROM COURSE WHERE course_name = %s", ['Cloud Native Architecture 101'], one=True)
            cid = new_course['course_id']

            add_mat_res = c.post(f'/instructor/material/add/{cid}', data={
                'title': 'Containerization Notes',
                'material_type': 'notes',
                'file_url': 'https://example.com/docker_notes.pdf'
            }, follow_redirects=True)
            self.assertEqual(add_mat_res.status_code, 200)

            create_quiz_res = c.post(f'/instructor/quiz/create/{cid}', data={
                'quiz_name': 'Cloud Fundamentals Checkpoint',
                'pass_mark': 50,
                'question[]': ['What command builds a Docker container image?'],
                'option_a[]': ['docker build'],
                'option_b[]': ['docker run'],
                'option_c[]': ['docker push'],
                'option_d[]': ['docker pull'],
                'correct_answer[]': ['A'],
                'topic[]': ['Cloud Microservices']
            }, follow_redirects=True)
            self.assertEqual(create_quiz_res.status_code, 200)
            print("  -> Phase 3 Passed Successfully!")

    # ---------------------------------------------------------
    # PHASE 4: STUDENT MODULE & QUIZ SCORING
    # ---------------------------------------------------------
    def test_phase_4_student_module(self):
        print("Testing Phase 4: Student Enrollment, Quiz Engine & Scoring...")
        with self.client as c:
            c.post('/login', data={
                'email': 'alex@student.com',
                'password': 'password123',
                'role': 'student'
            }, follow_redirects=True)

            course = query_db("SELECT * FROM COURSE WHERE course_name = %s", ['Cloud Native Architecture 101'], one=True)
            cid = course['course_id']

            enroll_res = c.post(f'/enroll/{cid}', follow_redirects=True)
            self.assertEqual(enroll_res.status_code, 200)

            quiz = query_db("SELECT * FROM QUIZ WHERE course_id = %s", [cid], one=True)
            qid = quiz['quiz_id']

            questions = query_db("SELECT * FROM QUESTION WHERE quiz_id = %s", [qid])
            submit_data = {}
            for q in questions:
                submit_data[f"q_{q['question_id']}"] = 'A'

            submit_res = c.post(f'/quiz/{qid}', data=submit_data, follow_redirects=True)
            self.assertEqual(submit_res.status_code, 200)
            print("  -> Phase 4 Passed Successfully!")

    # ---------------------------------------------------------
    # PHASE 5: NEW ADVANCED FEATURES (Streaks, Badges, Weak Topics, Groups, Chatbot, DNA)
    # ---------------------------------------------------------
    def test_phase_5_advanced_features(self):
        print("Testing Phase 5: 6 Advanced Features (Streaks, Badges, Weak Topics, Study Groups, Chatbot, DNA)...")
        with self.client as c:
            # Login as Alex Mercer
            c.post('/login', data={
                'email': 'alex@student.com',
                'password': 'password123',
                'role': 'student'
            }, follow_redirects=True)

            # 1. Test Chatbot API
            bot_res = c.post('/api/chatbot', json={'message': 'Tell me about weak topics'})
            self.assertEqual(bot_res.status_code, 200)
            self.assertIn('My Learning DNA', bot_res.get_json()['reply'])

            # 2. Test Study Groups List & View
            groups_res = c.get('/study_groups')
            self.assertEqual(groups_res.status_code, 200)
            self.assertIn(b'Study Groups & Circles', groups_res.data)

            group = query_db("SELECT * FROM STUDY_GROUP LIMIT 1", one=True)
            gid = group['group_id']

            # Post message in group
            post_msg_res = c.post(f'/study_group/post/{gid}', data={'message_text': 'Testing automated discussion post!'}, follow_redirects=True)
            self.assertEqual(post_msg_res.status_code, 200)
            self.assertIn(b'Message posted to group', post_msg_res.data)

            # 3. Test My Learning DNA Dashboard
            dna_res = c.get('/student/learning_dna')
            self.assertEqual(dna_res.status_code, 200)
            self.assertIn(b'My Learning DNA Profile', dna_res.data)
            self.assertIn(b'Badges & Achievements', dna_res.data)
            self.assertIn(b'Weak Topic Detector Diagnostics', dna_res.data)

            print("  -> Phase 5 Passed Successfully!")

if __name__ == '__main__':
    unittest.main()
