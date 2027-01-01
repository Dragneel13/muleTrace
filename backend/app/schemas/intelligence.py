from typing import Literal
from pydantic import Field
from . import Dataset, Input, Key, Window

Profile = Literal['payroll','merchant','education','donations','business','device']
Source = Literal['transaction','alert','account','investigation','trace','case']


class Scope(Window):
    kind: Source
    ref: Key
    profile: Profile | None = None


class Metric(Input):
    name: str
    observed: str
    reference: str
    start: int
    end: int
    count: int
    status: Literal['matched','contradictory','unknown']
    explanation: str


class Comparison(Input):
    profile: Profile
    version: str
    rationale: str
    periods: list[int]
    counts: list[int]
    metrics: list[Metric]
    overlap: list[str]
    coverage: str


class Assertion(Input):
    id: Key
    dataset: Dataset
    revision: str
    source: Source
    ref: Key
    subject: str
    category: Literal['supporting','mitigating','missing','verify']
    basis: Literal['observation','derived','model','analyst','unknown','recommendation']
    fact: str
    units: str | None = None
    observed_at: int | None = None
    method: str
    limitations: str
    verification: str
    stale: bool = False


class Bundle(Input):
    version: str = 'evidence-v1'
    dataset: Dataset
    revision: str
    kind: Source
    ref: Key
    as_of: int | None
    coverage: str
    items: list[Assertion]
    comparison: Comparison | None = None


class Assumptions(Input):
    volume: float = Field(ge=0,le=1e12)
    analysts: int = Field(ge=0,le=10000000)
    hours: float = Field(ge=0,le=24)
    minutes: float = Field(ge=0.001,le=1440)
    cost: float = Field(ge=0,le=1e9)


class Projection(Input):
    model: str
    cutoff: float = Field(ge=0,le=1)
    n: int
    tp: int
    fp: int
    fn: int
    tn: int
    precision: float | None
    recall: float | None
    alerts: float
    false_alerts: float
    misses: float
    workload: float
    capacity: int
    excess: float
    full_cost: float
    limited_cost: float


class Impact(Input):
    version: str
    artifact: str
    coverage: str
    comparable: bool
    points: list[Projection]
    warning: str | None
