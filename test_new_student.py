import unittest
from app import app
from db import init_db, query_db

class TestNewStudentExperience(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-key'
        init_db()

    def setUp(self):
        self.client = app.test_client()

    def test_new_student_entire_lifecycle(self):
        # 1. Register a brand new student
        reg_res = self.client.post('/register', data={
            'name': 'Fresh Student',
            'email': 'fresh@student.com',
            'password': 'password123',
            'role': 'student'
        }, follow_redirects=True)
        self.assertEqual(reg_res.status_code, 200)

        # 2. Login as this brand new student
        with self.client as c:
            login_res = c.post('/login', data={
                'email': 'fresh@student.com',
                'password': 'password123',
                'role': 'student'
            }, follow_redirects=True)
            self.assertEqual(login_res.status_code, 200)

            # 3. Visit homepage while logged in
            home_res = c.get('/')
            self.assertEqual(home_res.status_code, 200)
            self.assertIn(b'Fresh Student', home_res.data)

            # 4. Visit student dashboard with 0 enrollments
            dash_res = c.get('/student/dashboard')
            self.assertEqual(dash_res.status_code, 200)

            # 5. Visit learning DNA with 0 quiz attempts
            dna_res = c.get('/student/learning_dna')
            self.assertEqual(dna_res.status_code, 200)

            # 6. Visit Learning Compass
            compass_res = c.get('/student/compass')
            self.assertEqual(compass_res.status_code, 200)

            # 7. Visit CSE Skill Map
            skill_res = c.get('/student/skill_map')
            self.assertEqual(skill_res.status_code, 200)

            # 8. Visit Learning Mirror & Garden
            mirror_res = c.get('/student/mirror')
            self.assertEqual(mirror_res.status_code, 200)

            # 9. Visit Recovery Lab
            recovery_res = c.get('/student/recovery')
            self.assertEqual(recovery_res.status_code, 200)

            # 10. Visit Study Groups
            sg_res = c.get('/study_groups')
            self.assertEqual(sg_res.status_code, 200)

            # 11. Enroll into course 1
            enroll_res = c.post('/enroll/1', follow_redirects=True)
            self.assertEqual(enroll_res.status_code, 200)

            # 12. View enrolled course
            course_res = c.get('/course/1')
            self.assertEqual(course_res.status_code, 200)

            # 13. Submit a peer explanation (Teach Someone)
            teach_res = c.post('/student/mirror', data={
                'topic': 'SQL Joins & Grouping',
                'subject_area': 'DBMS',
                'explanation': 'INNER JOIN matches rows that have common values in both tables based on join condition.'
            }, follow_redirects=True)
            self.assertEqual(teach_res.status_code, 200)

            # 14. Create a new recovery plan
            new_plan_res = c.post('/student/recovery', data={
                'action': 'new_plan',
                'topic': 'Normalization & Dependencies',
                'subject_area': 'DBMS',
                'mistake_pattern': 'Confused 2NF partial dependencies with 3NF transitive dependencies'
            }, follow_redirects=True)
            self.assertEqual(new_plan_res.status_code, 200)

            # 15. Attempt quiz 1 as new student
            quiz_res = c.get('/quiz/1')
            self.assertEqual(quiz_res.status_code, 200)

            quiz_submit = c.post('/quiz/1', data={
                'q_1': 'B',
                'q_2': 'B',
                'q_3': 'B',
                'q_4': 'C'
            }, follow_redirects=True)
            self.assertEqual(quiz_submit.status_code, 200)

            # 16. Verify updated stats on dashboard and DNA
            dash_after = c.get('/student/dashboard')
            self.assertEqual(dash_after.status_code, 200)

            dna_after = c.get('/student/learning_dna')
            self.assertEqual(dna_after.status_code, 200)

if __name__ == '__main__':
    unittest.main()
