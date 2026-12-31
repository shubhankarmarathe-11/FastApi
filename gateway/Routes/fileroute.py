import os
from fastapi import APIRouter,Depends,Form,File,UploadFile,HTTPException
from fastapi.responses import JSONResponse,FileResponse,StreamingResponse
from Services.Global import Authenticatetoken
from starlette import status
from Services.FileService import GetFileStoreData,CombineChunks,DeleteFileData_db,GetFileStoreDataFromId,GetFileCount
from Config.envconfig import Settings,get_settings


env:Settings = get_settings(); 

userId = ""
# Upload_DIR = "/data/temp_upload"
Upload_DIR = env.upload_dir

MAX_COUNT = 2;

fileRouter = APIRouter(
    prefix="/api/file"
)


@fileRouter.get("/fetch_files_data")
async def Fetch_File_Data(
    userId=Depends(Authenticatetoken),
):

    try:
        result = await GetFileStoreData(UserId=userId)
        print(result)

        return JSONResponse(
            content= result,
            status_code=200
        )

    except Exception as e:
        print(e)
        raise HTTPException(
            status_code=401,
            detail="please try again"
        )

@fileRouter.get("/download_file/{file_id}")
async def DownloadFile(file_id:str):

    try:
        result = await GetFileStoreDataFromId(file_id=file_id)
        
    except Exception as e:
        print(e)
        raise HTTPException(
                    status_code=401,
                    detail="please try again"
        )

    safe_path = os.path.abspath(f"{result.filepath}.zip")
    print(safe_path)
    
    if not os.path.exists(safe_path):
        raise HTTPException(status_code=404, detail="File not found")

    def file_iterator():
        with open(safe_path, "rb") as file:
            while chunk := file.read(1024 * 1024):
                yield chunk

    return StreamingResponse(
        file_iterator(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{result.filename}.zip"'
        }
    )




@fileRouter.post("/upload_file")
async def UploadFileChunks(
    userId=Depends(Authenticatetoken),
    totalchunknumber:int = Form(...),
    currentChunk:int = Form(...),
    filename:str=Form(...),
    Chunk:UploadFile = File(...)
):

    try:

        getcount = await GetFileCount(UserId=userId);

        if (int(getcount) == MAX_COUNT):
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content="Storage limit reached. You cannot upload this file."
            )
        
    except Exception as e:
        print(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="please try again"
        )
    
    form = await Chunk.read();
    os.makedirs(f"{Upload_DIR}/{userId}/{filename}_chunks",exist_ok=True)
    os.makedirs(f"{Upload_DIR}/{userId}/{filename}",exist_ok=True)

    chunk_path = os.path.join(
        f"{Upload_DIR}/{userId}/{filename}_chunks",
        f"chunk_{currentChunk}"
    )    

    with open(chunk_path, "wb") as f:
        f.write(form)

    if(currentChunk == totalchunknumber-1 or totalchunknumber == 1):
        print("working")
        try:
            result = await CombineChunks(userId,filename,totalchunknumber)
        except:
            raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="not uploaded"
                )
        print(result)

    
    raise HTTPException(
        status_code=status.HTTP_200_OK,
        detail="uploaded"
    )


@fileRouter.delete("/delete_file/{file_id}")
async def DeleteFiles(file_id:str,userId=Depends(Authenticatetoken)):
    try:
        result = await DeleteFileData_db(UserId=userId,FileId=file_id)
    except Exception as e:
        print(e)
        raise HTTPException(
            status_code=status.HTTP_406_NOT_ACCEPTABLE,
            detail="please try again"
        )
