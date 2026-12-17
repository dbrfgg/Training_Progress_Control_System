from common import *
import secrets, csv, io
from pydantic import BaseModel,Field
from fastapi.responses import Response
class Plan(BaseModel):
 title:str; start_date:dt.date; end_date:dt.date; weekly_frequency:int=Field(gt=0,le=14); exercises:list[dict]; plan_id:int|None=None
class Workout(BaseModel):
 plan_revision_id:int; workout_date:dt.date; exercise:str; variant:str; activity:str; metric:str; unit:str; value:float=Field(ge=0,allow_inf_nan=False); sets:int|None=Field(default=None,gt=0); reps:int|None=Field(default=None,gt=0); comment:str=''; confirm:bool=True
class Correction(BaseModel): value:float=Field(ge=0,allow_inf_nan=False)
class Goal(BaseModel):
 title:str; exercise:str; variant:str; activity:str; metric:str; unit:str; target_value:float=Field(ge=0,allow_inf_nan=False); due_date:dt.date
class Checkpoint(BaseModel):
 goal_id:int; result_id:int|None=None; check_date:dt.date; status:str; comment:str=''
class AccessService:
 @staticmethod
 def client(c,u):
  if u['role']=='client': rows=find(c,'clients',user_id=u['id'])
  elif u['role']=='trainer': rows=find(c,'clients',trainer_id=find(c,'trainers',user_id=u['id'])[0]['id'])
  else: rows=[]
  reject(len(rows)!=1,'No demo client assigned',403); return rows[0]['id']
class WorkoutService:
 @staticmethod
 def validate(activity,metric,unit,sets=None,reps=None,workout=False):
  units={('strength','weight'):'kg',('cardio','duration'):'min',('cardio','distance'):'km'}; reject(units.get((activity,metric))!=unit,'Incompatible metric/unit'); reject(workout and activity=='strength' and (sets is None or reps is None),'Sets and reps required')
class ProgressService:
 @staticmethod
 def calculate(rows):
  values=[float(x['value']) for x in rows]; n=len(values)
  return {'count':n,'mean':sum(values)/n if n else None,'delta':values[-1]-values[0] if n>=2 else None,'percent':100*(values[-1]-values[0])/abs(values[0]) if n>=2 and values[0]!=0 else None,'warning':'Недостаточно данных для сравнения' if n<2 else None,'points':clean(rows)}
def audit(c,u,entity,id,action,before=None,after=None): add(c,'change_events',actor_id=u['id'],entity=entity,entity_id=id,action=action,before_data=clean(before),after_data=clean(after),created_at=now())
def init():
 meta.create_all(engine)
 with engine.begin() as c:
  if not find(c,'users'):
   ids={name:add(c,'users',login=name,password_hash=ph('demo123',secrets.token_hex(16)),role=name,full_name='Демо '+name) for name in ['client','trainer','admin']}; tr=add(c,'trainers',user_id=ids['trainer']); add(c,'clients',user_id=ids['client'],trainer_id=tr,subscription_status='active')
init()
@app.post('/api/plans')
def plan(data:Plan,u=Depends(actor)):
 role(u,'trainer'); reject(data.start_date>data.end_date or not data.exercises,'Invalid plan')
 with engine.begin() as c:
  cid=AccessService.client(c,u); pid=data.plan_id
  if pid:
   p=get(c,'training_plans',pid); reject(p['client_id']!=cid,'Forbidden',403); reject(p['status']=='Completed','Completed plan')
  else: pid=add(c,'training_plans',client_id=cid,title=data.title,status='Active')
  ver=max([x['version'] for x in find(c,'plan_revisions',plan_id=pid)],default=0)+1; rid=add(c,'plan_revisions',plan_id=pid,author_id=u['id'],version=ver,start_date=data.start_date,end_date=data.end_date,weekly_frequency=data.weekly_frequency,exercises=data.exercises); audit(c,u,'plan',pid,'revision',after={'revision':rid}); return {'plan_id':pid,'revision_id':rid,'version':ver}
@app.post('/api/workouts')
def workout(data:Workout,u=Depends(actor)):
 role(u,'client'); WorkoutService.validate(data.activity,data.metric,data.unit,data.sets,data.reps,True)
 with engine.begin() as c:
  cid=AccessService.client(c,u); rev=get(c,'plan_revisions',data.plan_revision_id); p=get(c,'training_plans',rev['plan_id']); reject(p['client_id']!=cid,'Forbidden',403); reject(p['status']!='Active' or not rev['start_date']<=data.workout_date<=rev['end_date'],'Plan not active for date'); wid=add(c,'workout_records',client_id=cid,plan_revision_id=rev['id'],workout_date=data.workout_date,status='Confirmed' if data.confirm else 'Draft',comment=data.comment); rid=add(c,'exercise_results',workout_id=wid,**data.model_dump(include={'exercise','variant','activity','metric','unit','value','sets','reps'})); audit(c,u,'workout',wid,'create',after={'result_id':rid}); return {'workout_id':wid,'result_id':rid}
@app.post('/api/workouts/{wid}/confirm')
def confirm(wid:int,u=Depends(actor)):
 role(u,'client')
 with engine.begin() as c:
  w=get(c,'workout_records',wid); reject(w['client_id']!=AccessService.client(c,u),'Forbidden',403); reject(w['status']!='Draft','Not draft'); change(c,'workout_records',wid,status='Confirmed'); audit(c,u,'workout',wid,'confirm',w,{'status':'Confirmed'}); return {'status':'Confirmed'}
@app.patch('/api/results/{rid}')
def correct(rid:int,data:Correction,u=Depends(actor)):
 role(u,'client')
 with engine.begin() as c:
  r=get(c,'exercise_results',rid); w=get(c,'workout_records',r['workout_id']); reject(w['client_id']!=AccessService.client(c,u),'Forbidden',403); change(c,'exercise_results',rid,value=data.value); audit(c,u,'exercise_result',rid,'correct',r,get(c,'exercise_results',rid)); return {'result_id':rid,'value':data.value}
def series(c,cid,exercise,variant,activity,metric,unit,start=None,end=None):
 WorkoutService.validate(activity,metric,unit); w=tables['workout_records']; r=tables['exercise_results']; q=select(r.c.id,w.c.workout_date,r.c.value).join(w,w.c.id==r.c.workout_id).where(w.c.client_id==cid,w.c.status=='Confirmed',r.c.exercise==exercise,r.c.variant==variant,r.c.activity==activity,r.c.metric==metric,r.c.unit==unit)
 if start: q=q.where(w.c.workout_date>=start)
 if end: q=q.where(w.c.workout_date<=end)
 return [dict(x) for x in c.execute(q.order_by(w.c.workout_date,r.c.id)).mappings()]
@app.get('/api/progress')
def progress(exercise:str,variant:str,activity:str,metric:str,unit:str,start:dt.date|None=None,end:dt.date|None=None,u=Depends(actor)):
 with engine.connect() as c: return ProgressService.calculate(series(c,AccessService.client(c,u),exercise,variant,activity,metric,unit,start,end))
@app.post('/api/goals')
def goal(data:Goal,u=Depends(actor)):
 role(u,'trainer'); WorkoutService.validate(data.activity,data.metric,data.unit)
 with engine.begin() as c:
  cid=AccessService.client(c,u); gid=add(c,'goals',client_id=cid,**data.model_dump()); audit(c,u,'goal',gid,'create',after=data.model_dump()); return {'goal_id':gid}
@app.post('/api/checkpoints')
def checkpoint(data:Checkpoint,u=Depends(actor)):
 role(u,'trainer','client'); reject(data.status not in ['Planned','Completed','Discuss'],'Invalid status')
 with engine.begin() as c:
  cid=AccessService.client(c,u); g=get(c,'goals',data.goal_id); reject(g['client_id']!=cid,'Forbidden',403)
  if data.result_id:
   r=get(c,'exercise_results',data.result_id); w=get(c,'workout_records',r['workout_id']); reject(w['client_id']!=cid or w['status']!='Confirmed' or any(g[k]!=r[k] for k in ['exercise','variant','activity','metric','unit']),'Incompatible result')
  elif data.status=='Completed': reject(True,'Result required')
  id=add(c,'checkpoints',author_id=u['id'],**data.model_dump()); audit(c,u,'checkpoint',id,'evaluate',after=data.model_dump()); return {'checkpoint_id':id,'status':data.status}
@app.get('/api/export')
def export(exercise:str,variant:str,activity:str,metric:str,unit:str,u=Depends(actor)):
 with engine.connect() as c: rows=series(c,AccessService.client(c,u),exercise,variant,activity,metric,unit)
 buf=io.StringIO(); writer=csv.writer(buf); writer.writerow(['id','date','value']); writer.writerows([x['id'],x['workout_date'],x['value']] for x in rows); return Response(buf.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=progress.csv'})
