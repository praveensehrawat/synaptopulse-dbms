import unittest
from app import app, query_db

class TestHomepageAndAI(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret'
        self.client = app.test_client()

    def test_guest_homepage(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'SynaptoPulse', res.data)
        self.assertIn(b'Master Modern Databases', res.data)
        self.assertIn(b'Daily DBMS Brain-Teaser', res.data)
        self.assertIn(b'Built Specifically for', res.data)

    def test_student_personalized_homepage(self):
        with self.client as c:
            login_res = c.post('/login', data={
                'email': 'alex@student.com',
                'password': 'password123',
                'role': 'student'
            }, follow_redirects=True)
            self.assertEqual(login_res.status_code, 200)

            # Visit homepage while logged in
            home_res = c.get('/')
            self.assertEqual(home_res.status_code, 200)
            self.assertIn(b'Alex Mercer', home_res.data)
            self.assertIn(b'Day Learning Streak', home_res.data)
            self.assertIn(b'Learning DNA Index', home_res.data)
            self.assertIn(b'Jump Back In', home_res.data)

    def test_daily_challenge_api(self):
        # 1. GET challenge
        res_get = self.client.get('/api/daily_challenge')
        self.assertEqual(res_get.status_code, 200)
        data = res_get.get_json()
        self.assertIn('question', data)
        self.assertIn('options', data)
        self.assertIn('correct_index', data)

        # 2. POST answer check - correct
        res_post_correct = self.client.post('/api/daily_challenge', json={
            'challenge_id': 1,
            'selected_index': 2
        })
        self.assertEqual(res_post_correct.status_code, 200)
        correct_data = res_post_correct.get_json()
        self.assertTrue(correct_data['correct'])
        self.assertIn('explanation', correct_data)

        # 3. POST answer check - incorrect
        res_post_wrong = self.client.post('/api/daily_challenge', json={
            'challenge_id': 1,
            'selected_index': 0
        })
        self.assertEqual(res_post_wrong.status_code, 200)
        wrong_data = res_post_wrong.get_json()
        self.assertFalse(wrong_data['correct'])

    def test_intelligent_chatbot(self):
        # 1. BCNF explanation
        res_bcnf = self.client.post('/api/chatbot', json={'message': 'Explain BCNF in detail'})
        self.assertEqual(res_bcnf.status_code, 200)
        self.assertIn('Boyce-Codd Normal Form', res_bcnf.get_json()['reply'])

        # 2. SQL Joins explanation
        res_joins = self.client.post('/api/chatbot', json={'message': 'How does an INNER JOIN work?'})
        self.assertEqual(res_joins.status_code, 200)
        self.assertIn('INNER JOIN', res_joins.get_json()['reply'])

        # 3. ACID Properties
        res_acid = self.client.post('/api/chatbot', json={'message': 'What are ACID properties?'})
        self.assertEqual(res_acid.status_code, 200)
        self.assertIn('Atomicity', res_acid.get_json()['reply'])

        # 4. Interactive Quiz Me mode
        res_quiz_me = self.client.post('/api/chatbot', json={'message': 'Quiz me on databases'})
        self.assertEqual(res_quiz_me.status_code, 200)
        self.assertIn('PulseBot Practice Challenge', res_quiz_me.get_json()['reply'])

        # 5. Answering quiz
        res_quiz_ans = self.client.post('/api/chatbot', json={'message': 'The answer is B'})
        self.assertEqual(res_quiz_ans.status_code, 200)
        self.assertIn('Correct', res_quiz_ans.get_json()['reply'])

        # 6. Student context-awareness
        with self.client as c:
            c.post('/login', data={
                'email': 'alex@student.com',
                'password': 'password123',
                'role': 'student'
            })
            res_student_ctx = c.post('/api/chatbot', json={'message': 'Tell me about my weak topics'})
            self.assertEqual(res_student_ctx.status_code, 200)
            reply = res_student_ctx.get_json()['reply']
            self.assertIn('Alex', reply)
            self.assertIn('My Learning DNA', reply)

    def test_pulse_companion_markup(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'id="pulseCompanion"', res.data)
        self.assertIn(b'id="pulseSpeechBubble"', res.data)
        self.assertIn(b'id="pulseVisorEyes"', res.data)
        self.assertIn(b'id="personalityBar"', res.data)
        self.assertIn(b'data-mode="mentor"', res.data)
        self.assertIn(b'data-mode="celebration"', res.data)
        self.assertIn(b'data-mode="focus"', res.data)
        self.assertIn(b'data-mode="friend"', res.data)

    def test_pulse_personalities(self):
        # 1. Identity / Introduction
        res_who = self.client.post('/api/chatbot', json={'message': 'Who are you?'})
        self.assertEqual(res_who.status_code, 200)
        self.assertIn("Hey! I'm Pulse!", res_who.get_json()['reply'])

        # 2. Celebration mode
        res_celeb = self.client.post('/api/chatbot', json={
            'message': 'Quiz me',
            'personality': 'celebration'
        })
        self.assertIn('BOOM!', res_celeb.get_json()['reply'])

        # 3. Focus mode
        res_focus = self.client.post('/api/chatbot', json={
            'message': 'Explain BCNF',
            'personality': 'focus'
        })
        self.assertIn('BCNF Definition', res_focus.get_json()['reply'])

        # 4. Friend mode
        res_friend = self.client.post('/api/chatbot', json={
            'message': 'Explain SQL joins',
            'personality': 'friend'
        })
        self.assertIn('Friendship Analogy', res_friend.get_json()['reply'])

if __name__ == '__main__':
    unittest.main()
