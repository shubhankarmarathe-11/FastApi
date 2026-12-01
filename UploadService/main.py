import os
from fastapi import FastAPI,Request,Response,HTTPException,Depends
from fastapi.responses import FileResponse
from Config.envConfig import Settings,get_settings
from starlette import status


app = FastAPI()
UPLOAD_DIR = "./uploads"

async def VerifyInternalToken(request:Request,env:Settings=Depends(get_settings)):
    internal_token = env.internal_token
    request_header_token = request.headers.get("x-internal-secret")

    if request_header_token is None or internal_token != request_header_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail={"message":"Access forbidden: Invalid token"})


@app.get("/")
def UploadRoot():
    print("Hello World")



# global route but only when url shortner create short url

@app.get("/api/download_file/{file_id}")
async def DownloadFile(file_id:str):

    safe_path = os.path.abspath(os.path.join(UPLOAD_DIR,file_id))
    print(safe_path)
    if not safe_path.startswith(os.path.abspath(UPLOAD_DIR)):
        raise HTTPException(status_code=400, detail="Invalid filename")

    if not os.path.exists(safe_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=safe_path,
        filename=file_id,
        media_type="application/octet-stream"
    )


@app.post("/api/upload_file",dependencies=[Depends(VerifyInternalToken)])
async def UploadFileChunks():
    pass


@app.delete("/api/delete_file/{file_id}",dependencies=[Depends(VerifyInternalToken)])
async def DeleteFile():
    pass

