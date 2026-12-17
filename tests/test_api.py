import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
os.environ['DATABASE_URL']='sqlite:///:memory:'
from main import app,ProgressService,init
from sqlalchemy.pool import StaticPool
import common,main
from sqlalchemy import create_engine
engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool); common.engine=main.engine=engine; init()
from fastapi.testclient import TestClient
c=TestClient(app); trainer=('trainer','demo123'); client=('client','demo123')
base={'exercise':'Press','variant':'standard','activity':'strength','metric':'weight','unit':'kg'}
def test_calculate(): assert ProgressService.calculate([{'value':40},{'value':50}])['percent']==25
def test_zero(): assert ProgressService.calculate([{'value':0},{'value':50}])['percent'] is None
def test_insufficient(): assert ProgressService.calculate([{'value':10}])['warning']
def test_workflow():
 p=c.post('/api/plans',auth=trainer,json={'title':'Plan','start_date':'2026-11-01','end_date':'2026-12-01','weekly_frequency':3,'exercises':[{'name':'Press'}]}); assert p.status_code==200,p.text
 rid=p.json()['revision_id']; d={**base,'plan_revision_id':rid,'sets':3,'reps':10}
 a=c.post('/api/workouts',auth=client,json={**d,'workout_date':'2026-11-10','value':40}); assert a.status_code==200,a.text
 b=c.post('/api/workouts',auth=client,json={**d,'workout_date':'2026-11-17','value':50}); assert b.status_code==200,b.text
 bad=c.post('/api/workouts',auth=client,json={**d,'unit':'min','workout_date':'2026-11-18','value':50}); assert bad.status_code==400
 draft=c.post('/api/workouts',auth=client,json={**d,'workout_date':'2026-11-19','value':80,'confirm':False}); assert draft.status_code==200
 p=c.get('/api/progress',auth=trainer,params=base); assert p.json()['count']==2 and p.json()['percent']==25
 assert c.patch('/api/results/'+str(b.json()['result_id']),auth=client,json={'value':52}).status_code==200
 with engine.connect() as conn: assert len(common.find(conn,'change_events',action='correct'))==1
 assert c.get('/api/progress',auth=trainer,params=base).json()['percent']==30
 g=c.post('/api/goals',auth=trainer,json={**base,'title':'Goal','target_value':52,'due_date':'2026-11-30'}); assert g.status_code==200,g.text
 q=c.post('/api/checkpoints',auth=trainer,json={'goal_id':g.json()['goal_id'],'result_id':b.json()['result_id'],'check_date':'2026-11-17','status':'Completed'}); assert q.status_code==200,q.text
 assert c.get('/api/export',auth=trainer,params=base).status_code==200
 assert c.get('/api/progress',auth=('admin','demo123'),params=base).status_code==403
def test_auth(): assert c.get('/api/progress',auth=('client','wrong'),params=base).status_code==401
