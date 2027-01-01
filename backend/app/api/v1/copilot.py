from fastapi import APIRouter,HTTPException
from ...services.copilot.answer import respond,digest
from ...services.copilot.provider import enabled,LIMIT
from ...services.copilot.tools import Tools,require
import json
from ...schemas.copilot import Scope,Ask,Answer,Approval,Evidence,Status,Scope
from ...schemas import Dataset,Key,Result
from ...repositories.state import session,get,put,audit
from ...core.config import IS_CLOUD
from ...core.security import get_actor

router=APIRouter(prefix='/copilot')

@router.get('/status')
def status()->Status:
    return Status(default='local',cloud_available=enabled(),limit=LIMIT)

@router.post('/query')
def query(req:Ask)->Answer:
    return respond(req)

@router.post('/summarize')
def summarize(req:Ask)->Answer:
    return respond(req,'summary')

@router.post('/report')
def report(req:Ask)->Answer:
    return respond(req,'report')

@router.get('/evidence/{eid}')
def evidence(eid:Key,dataset:Dataset,scope:Key)->Evidence:
    with session() as db:
        item=get(db,'citations',eid,dataset)['body']
    from ...repositories.ledger import version
    if item.get('revision') and item['revision']!=str(version(dataset)):
        raise HTTPException(409,'Stale evidence. Refresh the investigation.')
    ref=Evidence.model_validate(item['reference'])
    context=Scope.model_validate(item['context'])
    require(ref.dataset==context.dataset==dataset and ref.scope==scope==digest(context.model_dump_json()))
    expected_parts=[get_actor(),scope,ref.kind,ref.ref,ref.observation] if IS_CLOUD else [scope,ref.kind,ref.ref,ref.observation]
    require(ref.id==eid==digest(json.dumps(expected_parts)))
    tools=Tools(context.model_copy(deep=True))
    if context.replay:
        require(context.cutoff is not None and tools.hi==context.cutoff)
    return ref

@router.post('/approve')
def approve(req:Approval)->Result:
    answer=respond(Ask(context=req.context),'report')
    if not answer.draft or req.revision!=answer.revision:
        raise HTTPException(409,'Evidence changed. Refresh the draft.')
    with session(True) as db:
        c=get(db,'cases',req.context.case,req.context.dataset)
        audit(db,c,'approved draft','Analyst approved '+answer.revision)
        return put(db,'notes',c['dataset'],dict(reason=answer.draft,revision=answer.revision),c['id'])

