from typing import Literal,Annotated
from pydantic import BaseModel,ConfigDict,Field,model_validator,NaiveDatetime
from datetime import datetime

Dataset=Literal['benchmark','replay','case0','case1','case2','case3','case4','case5']
Key=Annotated[str,Field(pattern=r'^[a-zA-Z0-9_-]{1,64}$')]
Text=Annotated[str,Field(min_length=1,max_length=2000)]
Outcome=Literal['Pending Review','Needs Investigation','No Further Action','Escalated for Review']
class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,allow_inf_nan=False)

class Window(Input):
    dataset:Dataset='benchmark'
    start:NaiveDatetime=datetime(1900,1,1)
    end:NaiveDatetime=datetime(2100,1,1)
    @model_validator(mode='after')
    def order(self):
        if self.start>self.end: raise ValueError('Invalid date range')
        return self

class Search(Window):
    offset:int=Field(0,ge=0,le=20000000)
    limit:int=Field(25,ge=1,le=100)
    match:Literal['contains','transaction','account']='contains'
    q:str=Field('',max_length=64)
    tier:Literal['low','medium','high']|None=None
    channel:str|None=Field(None,max_length=50)
    currency:str|None=Field(None,max_length=40)
    bank:int|None=Field(None,ge=1,le=12)
    sort:Literal['score','timestamp']='timestamp'
    ascending:bool=False
    review:Outcome|None=None

class Graph(Window):
    account:Key|None=None
    transaction:int|None=Field(None,ge=-10000000,le=10000000)
    hops:int=Field(2,ge=1,le=5)
    nodes:int=Field(100,ge=2,le=200)
    edges:int=Field(150,ge=1,le=500)
    direction:Literal['forward','backward','both']='both'
    channel:str|None=Field(None,max_length=50)
    previous:Key|None=None
    @model_validator(mode='after')
    def seed(self):
        if (self.account is None)==(self.transaction is None): raise ValueError('Specify one seed')
        return self

class Trail(Graph):
    direction:Literal['forward','backward']='forward'
    amount:float|None=Field(None,gt=0,le=1e12)
    currency:str|None=Field(None,max_length=40)
    minimum:float=Field(0,ge=0,le=1e12)

from .intelligence import Profile

class Entity(Input):
    profile:Profile|None=None
    start:NaiveDatetime|None=None
    end:NaiveDatetime|None=None
    kind:Literal['account','transaction','alert','investigation','trace']
    ref:Key
    reason:Text

class Create(Entity):
    title:Text
    dataset:Dataset='benchmark'

class Update(Input):
    status:Literal['Open','Under Review','Escalated','Closed']|None=None
    priority:Literal['Low','Medium','High']|None=None
    reason:Text

class Note(Input):
    reason:Text

class Decision(Note):
    outcome:Outcome

class Playback(Input):
    action:Literal['play','pause','step','reset','seek']
    index:int=Field(0,ge=0,le=120)
    speed:float=Field(1,gt=0,le=100)

class Result(BaseModel):
    model_config=ConfigDict(extra='allow')
    dataset:Dataset|None=None

class Page(Result):
    items:list[dict]
    total:int

class Network(Result):
    id:str
    accounts:list[dict]
    timeline:list[dict]
    networks:list[dict]
    patterns:list[dict]
    limited:bool

class Trace(Result):
    id:str
    reported:str
    attributable:str
    unresolved:str
    links:list[dict]
    terminals:list[dict]
