import json
from fastapi import APIRouter,HTTPException,Depends
from starlette import status
from Services.Global import Authenticatetoken
from Config.envconfig import get_settings,Settings
from pydantic import BaseModel
from fastapi.responses import JSONResponse,RedirectResponse
from Services.Global import ForwardRequestToServices

userId = ""

class InsertLink(BaseModel):
    name:str
    slug:str
    longlink:str 
    expiretime:str

shortner = APIRouter(
    prefix="/api/short"
)
env:Settings = get_settings()

# Create short link
@shortner.post("/link")
async def InsertLink(InsertCred:InsertLink,userId = Depends(Authenticatetoken)):

    makeRequest = ForwardRequestToServices(f"{env.shorturl}/link",{"name":InsertCred.name,"slug":InsertCred.slug,"longlink":InsertCred.longlink,"expiretime":InsertCred.expiretime,"userId":userId},{"x-internal-secret":env.internal_token})
    response = await makeRequest.PostRequest()

    jsonResponse = JSONResponse(
        status_code=response.status_code,
        content=response.content.decode('utf-8')
    )
    return jsonResponse

@shortner.get("/link")
async def RetriveLink(userId = Depends(Authenticatetoken)):

    makeRequest = ForwardRequestToServices(f"{env.shorturl}/link/user/{userId}",{},{"x-internal-secret":env.internal_token})
    response = await makeRequest.GetRequest()
        
    jsonResponse = JSONResponse(
        status_code=response.status_code,
        content=response.content.decode('utf-8')
    )
    return jsonResponse


@shortner.get("/link/{analytics_id}")
async def LinkAnalytics(analytics_id:str,userId = Depends(Authenticatetoken)):
    
    makeRequest = ForwardRequestToServices(f"{env.shorturl}/link/{analytics_id}",{},{"x-internal-secret":env.internal_token})
    response = await makeRequest.GetRequest()
    print(response)
    
    jsonResponse = JSONResponse(
        status_code=response.status_code,
        content=response.content.decode('utf-8')
    )
    return jsonResponse

        
@shortner.delete("/link/{link_id}")
async def DeleteLink(link_id:str):


    makeRequest = ForwardRequestToServices(f"{env.shorturl}/link/{link_id}",{},{"x-internal-secret":env.internal_token})
    response = await makeRequest.DeleteRequest()
    
    jsonResponse = JSONResponse(
        status_code=response.status_code,
        content=response.content.decode('utf-8')
    )
    return jsonResponse


