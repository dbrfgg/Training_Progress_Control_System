import os, hashlib, hmac, datetime as dt, json
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Text, Numeric, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, Index, select, update, event
from sqlalchemy.dialects.postgresql import JSONB
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import HTMLResponse
from pathlib import Path
from decimal import Decimal
from schema_spec import TABLES, UNIQUE, CHECKS, INDEXES
ROOT=Path(__file__).resolve().parents[1]
meta=MetaData(); tables={}
def typ(s):
 if s.startswith('varchar'): return String(int(s.split('(')[1][:-1]))
 if s.startswith('numeric'): return Numeric(*map(int,s.split('(')[1][:-1].split(',')))
 return {'integer':Integer,'text':Text,'boolean':Boolean,'date':Date,'timestamp':DateTime,'jsonb':JSON().with_variant(JSONB(),'postgresql')}[s]
for name, desc, fields in TABLES:
 cols=[]
 for n, ty, rule, de in fields:
  args=[n,typ(ty)]
  if 'FK:' in rule: args.append(ForeignKey(rule.split('FK:')[1]+'.id'))
  cols.append(Column(*args,primary_key=rule=='PK',unique=rule=='UQ',nullable='NULL' in rule and rule!='PK'))
 tables[name]=Table(name,meta,*cols,*[UniqueConstraint(*x) for x in UNIQUE.get(name,[])],*[CheckConstraint(x) for x in CHECKS.get(name,[])])
for table,cols in INDEXES:
 Index('ix_'+table+'_'+'_'.join(cols),*(tables[table].c[x] for x in cols))
engine=create_engine(os.getenv('DATABASE_URL','sqlite:///'+str(ROOT/'demo.sqlite3')),connect_args={'check_same_thread':False} if os.getenv('DATABASE_URL','sqlite:').startswith('sqlite') else {})
if engine.dialect.name=='sqlite':
 @event.listens_for(engine,'connect')
 def fk_on(dbapi,record): dbapi.execute('PRAGMA foreign_keys=ON')
def add(c,t,**data): return c.execute(tables[t].insert().values(**data).returning(tables[t].c.id)).scalar_one()
def get(c,t,id):
 row=c.execute(select(tables[t]).where(tables[t].c.id==id)).mappings().first()
 if row is None: raise HTTPException(404,t+' not found')
 return dict(row)
def find(c,t,**where):
 q=select(tables[t]); q=q.filter_by(**where)
 return [dict(x) for x in c.execute(q).mappings()]
def change(c,t,id,**data): c.execute(update(tables[t]).where(tables[t].c.id==id).values(**data))
def now(): return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
def clean(x): return json.loads(json.dumps(x,default=str))
def ph(p,salt): return salt+'$'+hashlib.pbkdf2_hmac('sha256',p.encode(),salt.encode(),200000).hex()
def reject(condition,message,code=400):
 if condition: raise HTTPException(code,message)
app=FastAPI(title='Лабораторная работа №5'); security=HTTPBasic()
def actor(creds:HTTPBasicCredentials=Depends(security)):
 with engine.connect() as c:
  rows=find(c,'users',login=creds.username)
  if rows:
   u=rows[0]; stored=u['password_hash']; salt=stored.split('$')[0]
   if hmac.compare_digest(stored,ph(creds.password,salt)):
    if 'role_id' in u: u['role']=get(c,'roles',u['role_id'])['name']
    return u
 raise HTTPException(401,'Invalid login or password',headers={'WWW-Authenticate':'Basic'})
def role(u,*allowed): reject(u['role'] not in allowed,'Forbidden',403)
@app.get('/',response_class=HTMLResponse)
def home(): return (ROOT/'frontend'/'index.html').read_text(encoding='utf-8')
