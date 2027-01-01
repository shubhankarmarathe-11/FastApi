import httpx
import json
import jwt
from Services.tokens import DecodeToken,EncodeToken,DecodeRefreshToken
from fastapi import Request,Response,HTTPException
from Config.envconfig import Settings,get_settings
from Config.redisConnection import redisConnect
from Services.Ratelimitter import UpdateRateLimmiter
from datetime import timezone,timedelta,datetime
from starlette import status
from sqlmodel import Session
from Config.databaseConnection import engine,BlackListTokens


class ForwardRequestToServices():
    
    def __init__(self,url:str,json:dict,headers:dict):
        self.url = url;
        self.json = json
        self.headers = headers

    async def PostRequest(self):
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url=self.url,json=self.json,headers=self.headers)
                return response
        except :
            raise

    async def GetRequest(self):
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url=self.url,headers=self.headers)
                return response
        except :
            raise

    async def PutRequest(self):
        try:
            async with httpx.AsyncClient() as client:
                response = await client.put(url=self.url,json=self.json,headers=self.headers)
                return response
        except :
            raise

    async def DeleteRequest(self):
        try:
            async with httpx.AsyncClient() as client:
                response = await client.delete(url=self.url,headers=self.headers)
                return response
        except :
            raise




async def Authenticatetoken(request: Request,response:Response):

    isRefreshTokenAvailable = request.cookies.get("RefreshToken")
    isAccessTokenAvailable = request.cookies.get("AccessToken")

    if isRefreshTokenAvailable is None:

        response.delete_cookie(
            key="AccessToken",
            path="/"
        )
        response.delete_cookie(
            key="RefreshToken",
            path="/"
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={
                **dict(response.headers),
            },
            detail="Unauthorized access"
        )


    env: Settings = get_settings()
    try:
        decode_refresh_token = await DecodeRefreshToken(token=request.cookies.get("RefreshToken"), env=env)
    except:
        response.delete_cookie(key="AccessToken",path="/")
        response.delete_cookie(key="RefreshToken",path="/")
        raise HTTPException(
                    status_code=401,
                    detail="Invalid Token"
                )

    # find accesstoken in redis
    
    val = redisConnect.get(str(isAccessTokenAvailable))

    if val is None:

        with Session(engine) as session:
            result = session.query(BlackListTokens).filter(BlackListTokens.token == str(isAccessTokenAvailable)).first()
            if result != None:
                redisConnect.set(str(isAccessTokenAvailable),'expired')
                pass
            session.close()

    if val == "expired".encode('utf-8'):
        pass

    # decode accesstoken 
    try:
        decoded_access_token = await DecodeToken(token=str(isAccessTokenAvailable), env=env)
    except Exception as e:
        print(type(e))
        if type(e) == jwt.exceptions.ExpiredSignatureError:
            Insert = BlackListTokens(token= str(isAccessTokenAvailable))
            with Session(engine) as session:
                session.add(Insert)
                session.commit()
                session.close()

            exp_time = datetime.now(timezone.utc) + timedelta(seconds=1200)
            
            accessData = dict(exp=int(exp_time.timestamp()),userid=decode_refresh_token['userid'],role="customer",type="access")
            json.dumps(accessData)


            accesstoken = await EncodeToken(Data=accessData,env=env)
            
            response.set_cookie(
                key="AccessToken",
                value=str(accesstoken),
                httponly=True,
                secure= False if env.environment == "development" else True,
                samesite="lax" if env.environment == "development" else "lax",
                partitioned=False,
                expires=str(datetime.now() + timedelta(minutes=20))
            )

            raise HTTPException(
                status_code=status.HTTP_201_CREATED,
                headers={
                    **dict(response.headers),
                }
            )

        else:
            Insert = BlackListTokens(token=str(isAccessTokenAvailable))
            with Session(engine) as session:
                session.add(Insert)
                session.commit()
                session.close()
            
            redisConnect.set(str(isAccessTokenAvailable),'expired')
            
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid Token")

    ratelimit = await UpdateRateLimmiter(userid=decoded_access_token['userid'])
    if ratelimit == 'you are rate limited':
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS,detail="Rate Limited")

    userId = decoded_access_token['userid']
    return userId

