from src.app import create_app
from tests.support import StudentTestCase, PASSWORD


class WorkoutTests(StudentTestCase):
    def setUp(self):
        super().setUp()
        self.alice,self.aid=self.student()
        self.bob,self.bid=self.student('Bob','bob.demo@calstatela.edu')

    def routine(self):
        response=self.send(self.alice,'POST','/routines',{'name':'Campus circuit','activity':'Strength','duration_minutes':30,'instructions':'Three rounds'})
        self.assertEqual(response.status_code,201,response.json)
        return response.json['routine']

    def test_private_workout_crud_filters_and_summary(self):
        workout=self.workout(self.alice)
        self.workout(self.alice,workout_date='2026-12-08',activity='Running',duration_minutes=20)
        self.assertEqual(self.bob.get('/api/workouts').json['workouts'],[])
        for method in ['PATCH','DELETE']:
            self.assertEqual(self.send(self.bob,method,f"/workouts/{workout['id']}",{'duration_minutes':999}).status_code,404)
        response=self.send(self.alice,'PATCH',f"/workouts/{workout['id']}",{'duration_minutes':40})
        self.assertEqual(response.json['workout']['duration_minutes'],40)
        self.assertEqual(len(self.alice.get('/api/workouts?start=2026-12-07&end=2026-12-07&activity=STRENGTH').json['workouts']),1)
        self.assertEqual(self.alice.get('/api/workouts?start=2026-12-09&end=2026-12-07').status_code,400)
        self.assertEqual(self.send(self.alice,'PUT','/goals/2026-12-09',{'target_minutes':50}).status_code,201)
        summary=self.alice.get('/api/summary?week=2026-12-07').json
        self.assertEqual((summary['minutes'],summary['count'],summary['progress_percent']),(60,2,120.0))
        self.assertEqual(self.bob.get('/api/summary?week=2026-12-07').json['minutes'],0)
        self.assertIsNone(self.bob.get('/api/summary?week=2026-12-07').json['target_minutes'])
        self.assertEqual(self.send(self.alice,'DELETE',f"/workouts/{workout['id']}").status_code,204)
        self.assertEqual(self.alice.get('/api/summary?week=2026-12-07').json['minutes'],20)

    def test_routines_owner_controls_and_deleted_routine_history(self):
        routine=self.routine();rid=routine['id']
        self.assertEqual(self.bob.get('/api/routines').json['routines'],[])
        for method in ['PATCH','DELETE']:
            self.assertEqual(self.send(self.bob,method,f'/routines/{rid}',{'name':'Stolen'}).status_code,404)
        self.assertEqual(self.send(self.bob,'POST','/workouts',{'routine_id':rid,'workout_date':'2026-12-07','activity':'Strength','duration_minutes':30}).status_code,404)
        log=self.workout(self.alice,routine_id=rid)
        response=self.send(self.alice,'PATCH',f'/routines/{rid}',{'name':'Updated circuit','duration_minutes':45})
        self.assertEqual(response.json['routine']['duration_minutes'],45)
        self.assertEqual(self.send(self.alice,'DELETE',f'/routines/{rid}').status_code,204)
        log=self.alice.get('/api/workouts').json['workouts'][0]
        self.assertIsNone(log['routine_id']);self.assertEqual(log['routine_name'],'Campus circuit')
        log=self.send(self.alice,'PATCH',f"/workouts/{log['id']}",{'notes':'Changed after deletion'}).json['workout']
        self.assertEqual(log['routine_name'],'Campus circuit')

    def test_invalid_values_and_unknown_fields_do_not_write(self):
        for changes in [{'duration_minutes':0},{'duration_minutes':1441},{'duration_minutes':True},{'duration_minutes':2.5},
                        {'workout_date':'2026-02-30'},{'activity':' '},{'notes':'x'*1001},{'user_id':self.bid}]:
            payload={'workout_date':'2026-12-07','activity':'Running','duration_minutes':30};payload.update(changes)
            self.assertEqual(self.send(self.alice,'POST','/workouts',payload).status_code,400,changes)
        self.assertEqual(self.alice.get('/api/workouts').json['workouts'],[])
        self.assertEqual(self.send(self.alice,'PUT','/goals/2026-12-07',{'target_minutes':10081}).status_code,400)

    def test_accounts_and_workouts_survive_application_restart(self):
        self.workout(self.alice)
        second=create_app(self.config).test_client()
        csrf=second.get('/api/auth/session').json['csrf_token']
        response=second.post('/api/auth/login',json={'email':'alice.demo@calstatela.edu','password':PASSWORD},headers={'X-CSRF-Token':csrf})
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(second.get('/api/workouts').json['workouts']),1)
