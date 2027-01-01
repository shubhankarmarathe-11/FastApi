from fastapi import APIRouter,Depends,Response,Request,HTTPException
from fastapi.responses import JSONResponse
from Config.envconfig import get_settings,Settings
from pydantic import BaseModel,Field,EmailStr
import httpx
from datetime import datetime,timezone,timedelta
import json
from Services.Ratelimitter import AddRateLimmiter
from Services.tokens import EncodeToken
from starlette import status
from google.oauth2 import id_token
from google.auth.transport import requests
from Services.SuspendAccountService import MarkAccountSuspend,VerifyAccountStatus
from Services.Global import ForwardRequestToServices
from Config.redisConnection import redisConnect
from Config.databaseConnection import engine,LoginSessions
from sqlmodel import Session,select


class UserCred(BaseModel):
    username: str = Field(default="")
    email: EmailStr
    password: str = Field(default="",min_length=8,max_length=16)
    sub: str = Field(default="")
    picture: str = Field(default="")


class GoogleLogin(BaseModel):
    google_token: str

authrouter = APIRouter(
    prefix="/api/auth"
)


env:Settings = get_settings()

authurl = env.authurl


async def ReturnTokens(response:Response,env:Settings):
    try: 
        exp_time = datetime.now(timezone.utc) + timedelta(seconds=1200)
        exp_time2 = datetime.now(timezone.utc) + timedelta(seconds=30000)
        
        accessData = dict(exp=int(exp_time.timestamp()),userid=response.json()['detail']['userid'],role="customer",type="access")
        refreshData = dict(exp=int(exp_time2.timestamp()),userid=response.json()['detail']['userid'],role="customer",type="refresh")
        
        json.dumps(accessData)
        json.dumps(refreshData)
        
        accesstoken = await EncodeToken(Data=accessData,env=env)
        refreshtoken = await EncodeToken(Data=refreshData,env=env)

        return {'accesstoken':accesstoken,'refreshtoken':refreshtoken}

    except:
        raise


async def ReturnJSONResponse(response:Response,accesstoken:str,refreshtoken:str,env:Settings):
    try:
        jsonResponse = JSONResponse(
            status_code=response.status_code,
            content=response.json()['detail']['message']
        )
        jsonResponse.delete_cookie(key='RefreshToken',path="/")
        jsonResponse.delete_cookie(key='AccessToken',path="/")
        
        # Access Token Set
        jsonResponse.set_cookie(
            key="AccessToken",
            value=str(accesstoken),
            httponly=True,
            secure= False if env.environment == "development" else True,
            samesite="lax" if env.environment == "development" else "lax",
            partitioned=False,
            expires=str(datetime.now() + timedelta(minutes=20))
        )
        
        # Refresh Token Set
        jsonResponse.set_cookie(
            key="RefreshToken",
            value=str(refreshtoken),
            httponly=True,
            secure= False if env.environment == "development" else True,
            samesite="lax" if env.environment == "development" else "lax",
            partitioned=False,
            expires=str(datetime.now() + timedelta(minutes=500))
        )

        AddRateLimmiter(response.json()['detail']['userid'])

        return jsonResponse
    except:
        raise


# async def MarkEmailLoggedIn(email:str,rt:str):
#     try:
#         Insert = LoginSessions(email=email,RefreshToken=rt)
#         with Session(engine) as session:
#             session.add(Insert)
#             session.commit()
#             session.close()

#         return "Inserted"
#     except:
#         raise



@authrouter.post("/login")
async def LoginRoute(res:Response,userCred:UserCred,env:Settings = Depends(get_settings)):
    try:
        is_account_suspended = await VerifyAccountStatus(str(userCred.email))
        if is_account_suspended is not None:
            return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content="Account is Suspended"
                )

    except Exception as e:
        print(e)

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content="please try again"
        )

    if redisConnect.get(f"{userCred.email}_already_loggedin") is not None:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content="You already loggedin on other device"
        )
        

    try:
        makeRequest = ForwardRequestToServices(f"{authurl}/login",{"email":userCred.email,"password":userCred.password},{"x-internal-secret":env.internal_token})
        response = await makeRequest.PostRequest()
        
        if(response.status_code == status.HTTP_200_OK):

            tokens = await ReturnTokens(response,env);

            jsonResponse = await ReturnJSONResponse(response,tokens['accesstoken'],tokens['refreshtoken'],env)

            # marklogin = await MarkEmailLoggedIn(userCred.email,tokens['refreshtoken'])

            redisConnect.set(f"{userCred.email}_already_loggedin",tokens['refreshtoken']);
            
            return jsonResponse
            
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()['detail']['message'] if response.json()['detail']['message'] else response.json()
        )

    except Exception as e:
        print(e)
        return None    

@authrouter.post("/signup")
async def SignupRoute(res:Response,userCred:UserCred,env:Settings = Depends(get_settings)):
    try:
        is_account_suspended = await VerifyAccountStatus(str(userCred.email))
        if is_account_suspended is not None:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content="Account is Suspended"
            )
            
    except Exception as e:
        print(e)

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content="please try again"
        )
    
    print(UserCred)
    try:

        makeRequest = ForwardRequestToServices(f"{authurl}/signup",{"username":userCred.username,"email": userCred.email, "password": userCred.password, "sub": userCred.sub,"picture": userCred.picture},{"x-internal-secret":env.internal_token})
        response = await makeRequest.PostRequest()

        if(response.status_code == status.HTTP_201_CREATED):
            tokens = await ReturnTokens(response,env);
            jsonResponse = await ReturnJSONResponse(response,tokens['accesstoken'],tokens['refreshtoken'],env)
                
            return jsonResponse
        
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()['detail']['message'] if response.json()['detail']['message'] else response.json()
        )
    except Exception as e:
        print(e)
        return None




@authrouter.post("/update_password")
async def UpdatePasswordFun(userCred:UserCred,env:Settings = Depends(get_settings)):

    makeRequest = ForwardRequestToServices(f"{authurl}/update_password",{"email": userCred.email, "password": userCred.password},{"x-internal-secret":env.internal_token})
    response = await makeRequest.PostRequest()    

    return JSONResponse(
        status_code=response.status_code,
        content=response.json()['detail'] if response.json()['detail'] else response.json()
    )
    

@authrouter.post("/login/google")
async def GoogleAuth(Cred:GoogleLogin,env:Settings = Depends(get_settings)):
    GOOGLE_CLIENT_ID = env.google_client_id
    url = env.authurl

    try:
        transport_request = requests.Request()

        user_info = id_token.verify_oauth2_token(
            Cred.google_token,
            transport_request,
            GOOGLE_CLIENT_ID
        )

        try:
            is_account_suspended = await VerifyAccountStatus(str(user_info['email']))
            print("is_account-",is_account_suspended)
            if is_account_suspended is not None:
                return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content="Account is Suspended"
                    )
                    
        except Exception as e:
            print(e)
        
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content="please try again"
            )

        makeRequest = ForwardRequestToServices(f"{authurl}/login/google",{"username":user_info['name'],"email": user_info['email'], "sub": user_info['sub'],"picture": user_info['picture']},{"x-internal-secret":env.internal_token})
        response = await makeRequest.PostRequest()

        if(response.status_code == status.HTTP_200_OK):
            tokens = await ReturnTokens(response,env);

            jsonResponse = await ReturnJSONResponse(response,tokens['accesstoken'],tokens['refreshtoken'],env)
    
            return jsonResponse
            
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()['detail']['message'] if response.json()['detail']['message'] else response.json()
        )

    except Exception as e:
        print(f"Invalid token: {e}")
        return None


@authrouter.post("/signup/google")
async def GoogleAuth(Cred:GoogleLogin,response:Response,request:Request,env:Settings = Depends(get_settings)):
    GOOGLE_CLIENT_ID = env.google_client_id
    url = env.authurl

    try:
        transport_request = requests.Request()

        user_info = id_token.verify_oauth2_token(
            Cred.google_token,
            transport_request,
            GOOGLE_CLIENT_ID
        )

        try:
            is_account_suspended = await VerifyAccountStatus(str(user_info['email']))
            if is_account_suspended is not None:
                return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content="Account is Suspended"
                )
            
        except Exception as e:
            print(e)

            return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content="please try again"
            )
    
        makeRequest = ForwardRequestToServices(f"{authurl}/signup/google",{"username":user_info['name'],"email": user_info['email'], "sub": user_info['sub'],"picture": user_info['picture']},{"x-internal-secret":env.internal_token})
        response = await makeRequest.PostRequest()

        if(response.status_code == status.HTTP_201_CREATED):

            tokens = await ReturnTokens(response,env);
            jsonResponse = await ReturnJSONResponse(response,tokens['accesstoken'],tokens['refreshtoken'],env)
            
            return jsonResponse
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()['detail']['message'] if response.json()['detail']['message'] else response.json()
        )
    
    except Exception as e:
        print(f"Invalid token: {e}")
        return None



    
