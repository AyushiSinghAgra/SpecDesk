import json
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.db.models import LLMUsageLog, User
from app.db.session import get_db
from app.schemas.triage import TriageRequest, TriageResponse, TriageResult
from app.services.llm_client import call_structured_llm, streaming_response

router = APIRouter(prefix='/triage', tags=['triage'])

PROMPT_VERSION = 'triage_v1'
PROMPT_PATH =  Path(__file__).resolve().parents[1]/'prompts'/'triage_v1.md'

@router.post("", response_model=TriageResponse)
def triage_ticket(
    payload: TriageRequest,
    current_user : User = Depends(get_current_user), 
    db : Session = Depends(get_db),
    ) -> TriageResponse:
 request_id = str(uuid4())
 system_prompt = PROMPT_PATH.read_text(encoding = 'utf-8')
 user_prompt = f"Title: {payload.title}\n Description : {payload.description}"

 try:
  result = call_structured_llm(system_prompt, user_prompt, TriageResult)
 except Exception as e:
  db.add(LLMUsageLog(request_id = request_id, tenant_id = current_user.tenant_id, endpoint = 'api/v1/triage', model = 'gpt-4o-min', prompt_version = PROMPT_VERSION,
                     status = 'error'))
  db.commit()
  raise HTTPException (status_code=status.HTTP_502_BAD_GATEWAY, detail = f'llm call failed : {e}')

 is_truncated = result['finish_reason'] == 'length' or result['parsed'] == None

 db.add(
  LLMUsageLog(
   request_id = request_id,
   tenant_id = current_user.tenant_id, 
   endpoint = 'api/v1/triage', model = 'gpt-4o-mini', prompt_version = PROMPT_VERSION,
   tokens_in=result["tokens_in"],
   tokens_out=result["tokens_out"],
   estimated_cost_usd=result["estimated_cost_usd"],
   latency_ms=result["latency_ms"],
   finish_reason=result["finish_reason"],
   status="truncated" if is_truncated else "success",
  )
 )
 db.commit()

 if is_truncated:
  raise HTTPException( status_code = status.HTTP_502_BAD_GATEWAY, 
                      detail = 'llm output was trunctaed before completing valid JSON')

 return TriageResponse(
  triage = result['parsed'],
  request_id = request_id,
  tokens_in= result['tokens_in'],
  tokens_out= result['tokens_out'],
  estimated_cost_usd=result['estimated_cost_usd'],
  latency_ms= result['latency_ms']
 )

@router.post('/stream')
def streaming(payload : TriageRequest, 
              current_user : User =  Depends(get_current_user), 
              db : Session = Depends(get_db)) -> StreamingResponse :
 request_id = str(uuid4())
 system_prompt = PROMPT_PATH.read_text(encoding = 'utf-8') + 'respind in clear, consice triage report in markdown'
 user_prompt = f'Title : {payload.title}\n description : {payload.description}'
 
 def event_generator():
  try:
   final_meta = None
   status_label = 'success'
   for event in streaming_response(system_prompt, user_prompt):
    if event['type'] == 'token':
     data = {
      'type' : 'token',
      'content' : event['content']
     }
     yield f'data: {json.dumps(data)}\n\n'
    elif event['type'] == 'done':
     final_meta = event
     if event['finish_reason'] == 'length':
      status_label = 'truncated'
     data = {
      "type": "done",
      "request_id": request_id,
      "finish_reason": event["finish_reason"],
      "tokens_in": event["tokens_in"],
      "tokens_out": event["tokens_out"],
      "estimated_cost_usd": event["estimated_cost_usd"],
      "latency_ms": event["latency_ms"],
     }
     yield f'data : {json.dumps(data)}\n\n'
  except Exception as e:
   status_label = 'error'
   error_event = {
    'type' : 'error',
    'request_id' : request_id,
    'detail' : f'Streaming request failed : {e}'
   }
   yield f'data{json.dumps(error_event)}'
  finally :
   db.add(LLMUsageLog(
        request_id=request_id,
        tenant_id=current_user.tenant_id,
        endpoint="/api/v1/triage/stream",
        model=final_meta["model"] if final_meta else "gpt-4o-mini",
        prompt_version=PROMPT_VERSION,
        tokens_in=final_meta["tokens_in"] if final_meta else 0,
        tokens_out=final_meta["tokens_out"] if final_meta else 0,
        estimated_cost_usd=(
            final_meta["estimated_cost_usd"] if final_meta else 0.0
        ),
        latency_ms=final_meta["latency_ms"] if final_meta else 0,
        finish_reason=final_meta["finish_reason"] if final_meta else None,
        status=status_label,
   ))
   db.commit()

 return StreamingResponse(
    event_generator(),
    media_type = 'text/event-stream',
    headers = {
        'Cache-Control' : 'no-cache',
        'Connection' : 'keep-alive',
        'X-Accel-buffering' : 'no'
    }
   )
     