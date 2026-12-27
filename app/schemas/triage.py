from typing import Literal
from pydantic import Field, BaseModel

class TriageRequest(BaseModel):
    title : str = Field(min_length=3, max_length=100)
    description : str = Field(min_length=5)

class TriageResult(BaseModel):
    category : Literal[ 'bug' , 'access' , 'billing' , 'feature' , 'incident']
    severity : Literal ['low' , 'medium' , 'high' , 'critical']
    summary : str
    suggested_team : str    
    missing_info : str
    acceptance_criteria : str

class TriageResponse(BaseModel):
    triage : TriageResult
    request_id : str
    tokens_in : int
    tokens_out : int
    estimated_cost_usd : float
    latency_ms : int
