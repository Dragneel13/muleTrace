"""No raw questions, entity identifiers, numbers, notes or free text cross this boundary."""
import json,os,re
from pathlib import Path
from pydantic import BaseModel,ConfigDict,StrictInt

CONFIG=json.loads(Path('configs/copilot_config.json').read_text(encoding='utf-8-sig'))
LIMIT=max(1,min(32,int(os.getenv('COPILOT_MAX_EVIDENCE_ITEMS',CONFIG['max_evidence_items']))))
TIMEOUT=max(.1,min(20,float(os.getenv('COPILOT_TIMEOUT_SECONDS',CONFIG['timeout_seconds']))))

def enabled():
    allow_cloud = os.getenv('COPILOT_ALLOW_CLOUD_LLM', 'false').strip().lower() in ('1', 'true', 'yes')
    return (
        os.getenv('COPILOT_PROVIDER', 'local') == 'gemini'
        and allow_cloud
        and bool(os.getenv('GEMINI_API_KEY'))
        and bool(re.fullmatch('[a-zA-Z0-9._-]+', os.getenv('GEMINI_MODEL', '')))
    )

class Plan(BaseModel):
    model_config=ConfigDict(extra='forbid')
    order:list[StrictInt]

def generate(intent,kinds):
    from google import genai
    from google.genai import types
    options=types.HttpOptions(timeout=int(TIMEOUT*1000),retry_options=types.HttpRetryOptions(attempts=1))
    with genai.Client(api_key=os.environ['GEMINI_API_KEY'],http_options=options) as client:
        result=client.models.generate_content(model=os.environ['GEMINI_MODEL'],
            contents=f'Prioritize evidence types for {intent}. Return each zero-based index once. Types: {json.dumps(kinds)}',
            config=types.GenerateContentConfig(temperature=0,max_output_tokens=512,
                response_mime_type='application/json',response_json_schema=Plan.model_json_schema()))
        return result.text

def assist(answer,opt_in):
    if not opt_in or not answer.evidence: return answer
    answer.mode='local-fallback'
    if not enabled(): return answer
    try:
        raw=generate(answer.intent,[x.kind for x in answer.evidence])
        if len(raw)>4096: return answer
        order=Plan.model_validate_json(raw).order
        if sorted(order)!=list(range(len(answer.evidence))): return answer
        answer.evidence=[answer.evidence[i] for i in order]
        answer.observations=[e.observation for e in answer.evidence]
        answer.mode='gemini-assisted'
    except Exception:
        pass
    return answer

