import json
from tests.support import StudentTestCase


class CollaborationTests(StudentTestCase):
    def setUp(self):
        super().setUp()
        self.alice, self.aid = self.student(discoverable=True)
        self.bob, self.bid = self.student('Bob Runner', 'bob.demo@calstatela.edu', discoverable=True)
        self.eve, self.eid = self.student('Eve', 'eve.demo@calstatela.edu')

    def test_directory_opt_in_filters_and_private_fields(self):
        pending, _ = self.student('Pending', 'pending.demo@calstatela.edu', verify=False)
        result = self.alice.get('/api/students?q=RUNNER&activity=Strength&day=0').json
        self.assertEqual([p['id'] for p in result['students']], [self.bid])
        self.assertNotIn('@calstatela.edu', json.dumps(result))
        self.assertEqual(self.alice.get('/api/students?day=1').json['students'], [])
        self.assertEqual(self.alice.get(f'/api/students/{self.eid}').status_code, 404)
        self.assertEqual(self.send(self.bob, 'PUT', '/profile', {'discoverable': False}).status_code, 200)
        self.assertEqual(self.alice.get('/api/students').json['students'], [])
        self.assertEqual(pending.get('/api/students').status_code, 401)

    def test_profile_availability_and_discovery_validation(self):
        for payload in [{'discoverable': True}, {'availability': [{'day': 0, 'start': '10:00', 'end': '09:00'}]},
                        {'availability': [{'day': 0, 'start': '09:00', 'end': '10:00'}, {'day': 0, 'start': '09:30', 'end': '11:00'}]},
                        {'experience': 'expert'}, {'interests': ['Invented']}, {'email': 'change@calstatela.edu'}]:
            self.assertEqual(self.send(self.eve, 'PUT', '/profile', payload).status_code, 400, payload)
        response = self.send(self.eve, 'PUT', '/profile', {'display_name': '<script>alert(1)</script>', 'fitness_goals': 'Consistency'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json['profile']['discoverable'])

    def test_invitation_permissions_duplicate_and_acceptance(self):
        response = self.send(self.alice, 'POST', '/partner-requests', {'recipient_id': self.bid, 'message': 'Monday workout?'})
        rid = response.json['request']['id']
        for client, recipient in [(self.alice,self.bid), (self.bob,self.aid)]:
            self.assertEqual(self.send(client, 'POST', '/partner-requests', {'recipient_id':recipient}).status_code,409)
        for client in [self.alice,self.eve]:
            self.assertEqual(self.send(client,'POST',f'/partner-requests/{rid}/respond',{'action':'accept'}).status_code,404)
        self.assertEqual(self.eve.get('/api/partner-requests').json['requests'],[])
        self.assertEqual(self.send(self.bob,'POST',f'/partner-requests/{rid}/respond',{'action':'accept'}).status_code,200)
        self.assertEqual(self.send(self.bob,'POST',f'/partner-requests/{rid}/respond',{'action':'decline'}).status_code,409)
        self.assertEqual(self.alice.get('/api/partners').json['partners'][0]['id'],self.bid)
        self.assertEqual(self.send(self.alice,'POST','/partner-requests',{'recipient_id':self.aid}).status_code,400)

    def test_decline_cooldown_and_sender_cancel(self):
        rid = self.send(self.alice,'POST','/partner-requests',{'recipient_id':self.bid}).json['request']['id']
        self.assertEqual(self.send(self.bob,'DELETE',f'/partner-requests/{rid}').status_code,404)
        self.assertEqual(self.send(self.bob,'POST',f'/partner-requests/{rid}/respond',{'action':'decline'}).status_code,200)
        self.assertEqual(self.send(self.alice,'POST','/partner-requests',{'recipient_id':self.bid}).status_code,409)
        rid = self.send(self.eve,'POST','/partner-requests',{'recipient_id':self.bid}).json['request']['id']
        self.assertEqual(self.send(self.eve,'DELETE',f'/partner-requests/{rid}').status_code,204)
        self.assertEqual(self.send(self.bob,'POST',f'/partner-requests/{rid}/respond',{'action':'accept'}).status_code,409)

    def proposal(self):
        return self.send(self.alice,'POST','/shared-goals',{'partner_id':self.bid,'title':'Together this week','week':'2026-12-09','target_minutes':120})

    def test_shared_goal_requires_partnership_and_separate_consent(self):
        self.assertEqual(self.proposal().status_code,403)
        self.connect_students(self.alice,self.bid,self.bob)
        self.workout(self.alice,duration_minutes=30)
        self.workout(self.bob,duration_minutes=45)
        self.workout(self.bob,workout_date='2026-12-14',duration_minutes=100)
        response = self.proposal();self.assertEqual(response.status_code,201)
        goal = response.json['goal'];gid = goal['id']
        self.assertEqual(goal['week_start'],'2026-12-07')
        self.assertIsNone(goal['partner_minutes'])
        self.assertEqual(self.eve.get(f'/api/shared-goals/{gid}').status_code,404)
        self.assertEqual(self.send(self.eve,'POST',f'/shared-goals/{gid}/respond',{'action':'accept'}).status_code,404)
        self.assertEqual(self.send(self.alice,'POST',f'/shared-goals/{gid}/respond',{'action':'accept'}).status_code,403)
        response = self.send(self.bob,'POST',f'/shared-goals/{gid}/respond',{'action':'accept'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json['goal']['minutes'],75)
        self.assertEqual(response.json['goal']['partner_minutes'],30)
        self.assertNotIn('private note',json.dumps(response.json))
        self.assertEqual(self.bob.get('/api/workouts').json['workouts'][0]['user_id'],self.bid)
        archived = self.send(self.alice,'POST',f'/shared-goals/{gid}/respond',{'action':'archive'}).json['goal']
        self.assertIsNone(archived['minutes'])
        self.assertIsNone(self.bob.get(f'/api/shared-goals/{gid}').json['goal']['partner_minutes'])

    def test_ending_partnership_stops_pending_and_active_sharing(self):
        self.connect_students(self.alice,self.bid,self.bob)
        gid = self.proposal().json['goal']['id']
        self.send(self.bob,'POST',f'/shared-goals/{gid}/respond',{'action':'accept'})
        pending = self.proposal().json['goal']['id']
        self.assertEqual(self.send(self.eve,'DELETE',f'/partners/{self.bid}').status_code,404)
        self.assertEqual(self.send(self.alice,'DELETE',f'/partners/{self.bid}').status_code,204)
        for goal in self.bob.get('/api/shared-goals').json['goals']:
            self.assertEqual(goal['status'],'archived');self.assertIsNone(goal['minutes'])
        self.assertEqual(self.send(self.bob,'POST',f'/shared-goals/{pending}/respond',{'action':'accept'}).status_code,409)
        self.assertEqual(self.alice.get('/api/partners').json['partners'],[])
