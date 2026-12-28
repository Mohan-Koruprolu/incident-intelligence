import logging
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from service import make_app
import engine
import warehouse
import workflow
logging.basicConfig(level=logging.INFO)
app,authorize=make_app("SentinelAI")

class Log(BaseModel):
    id:str=Field(min_length=1,max_length=100)
    message:str=Field(max_length=4000)
class Event(BaseModel):
    service:str=Field(min_length=1,max_length=100)
    metrics:dict[str,float]=Field(max_length=100)
    logs:list[Log]=Field(max_length=1000)
class Confirmation(BaseModel):
    incident_id:str=Field(min_length=1,max_length=100)
    service:str=Field(min_length=1,max_length=100)
    cause:str
    independently_verified:bool

@app.post("/v1/investigate",dependencies=[Depends(authorize)])
def investigate(body:Event):
    return workflow.investigate(body.model_dump())

@app.post("/v1/confirm",dependencies=[Depends(authorize)])
def confirm(body:Confirmation):
    if not body.independently_verified or body.cause not in engine.RULES:
        raise HTTPException(422,"Independent confirmation and known cause required")
    return {"recorded":warehouse.confirm(body.incident_id,body.service,body.cause)}
