import unittest
from app import app, query_db

class SynaptoPulseTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret'
        self.client = app.test_client()

    def test_01_index_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'SynaptoPulse', response.data)

    def test_02_login_pages(self):
        response = self.client.get('/login')
        self.assertEqual(response.status_code, 200)

    def test_03_student_flow(self):
        # Login as student alex@student.com
        with self.client:
            res = self.client.post('/login', data={
                'email': 'alex@student.com',
                'password': 'password123',
                'role': 'student'
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Student Portal', res.data)

            # Access student dashboard
            res_dash = self.client.get('/student/dashboard')
            self.assertEqual(res_dash.status_code, 200)

    def test_04_instructor_flow(self):
        with self.client:
            res = self.client.post('/login', data={
                'email': 'alan@synaptopulse.com',
                'password': 'password123',
                'role': 'instructor'
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Instructor Management Suite', res.data)

    def test_05_admin_flow(self):
        with self.client:
            res = self.client.post('/login', data={
                'email': 'admin@synaptopulse.com',
                'password': 'admin123',
                'role': 'admin'
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b'Admin Operations Control Portal', res.data)

if __name__ == '__main__':
    unittest.main()
