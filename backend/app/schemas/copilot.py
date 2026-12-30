from typing import Literal
from pydantic import Field,model_validator
from . import Input,Window,Key,Dataset

class Scope(Window):
    account:Key|None=None
    transaction:int|None=Field(None,ge=-10000000,le=10000000)
    investigation:Key|None=None
    trace:Key|None=None
    case:Key|None=None
    focus:Key|None=None
    replay:Key|None=None
    cutoff:int|None=Field(None,ge=0,le=4102444800)
    @model_validator(mode='after')
    def replay_scope(self):
        if self.replay and (not self.dataset.startswith('case') or self.case or self.trace or self.investigation):
            raise ValueError('Replay must use a separate scenario scope')
        if self.cutoff is not None and not self.replay: raise ValueError('Replay session required')
        return self

class Ask(Input):
    context:Scope
    question:str=Field('',max_length=600)
    cloud:bool=False

class Evidence(Input):
    id:Key
    dataset:Dataset
    kind:Literal['transaction','account','pattern','trace','case','investigation','evaluation','replay']
    ref:Key
    observation:str=Field(max_length=2400)
    scope:str

class Answer(Input):
    intent:str
    summary:str
    observations:list[str]
    evidence:list[Evidence]
    risk:list[str]
    decreasing:list[str]=Field(default_factory=list)
    mitigating:list[str]
    missing:list[str]
    next_steps:list[str]
    provenance:str
    limitations:list[str]
    mode:Literal['local','local-fallback','gemini-assisted']='local'
    draft:str|None=None
    revision:str|None=None

class Approval(Input):
    context:Scope
    revision:Key
    approved:Literal[True]

class Status(Input):
    default:str
    cloud_available:bool
    limit:int

