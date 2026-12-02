import os
import shutil
from fastapi import APIRouter,Depends,Form,File,UploadFile,HTTPException
from fastapi.responses import JSONResponse
from Routes.router import Authenticatetoken
from starlette import status
from datetime import datetime
from sqlmodel import Session,select
from Config.databaseConnection import FileDescModel,engine
import uuid
import json
from fastapi.encoders import jsonable_encoder


 
userId = ""
Upload_DIR = "../temp_upload"

fileRouter = APIRouter(
    prefix="/api/file"
)



async def InsertFileData(filename:str,fileSize:str,UserId:str):
    print("Insertfiledata--0",UserId)
    Insert = FileDescModel(filename=filename,filesize=fileSize,userId=uuid.UUID(UserId))

    with Session(engine) as session:
        session.add(Insert)
        session.commit()
        session.close()

async def GetFileStoreData(UserId:str):

    final_rows = []

    with Session(engine) as session:
        query = select(FileDescModel).where(FileDescModel.userId == uuid.UUID(UserId))
        execute_it = session.exec(query)
        result = execute_it.all()

        session.close();

    return jsonable_encoder(result)


async def CombineChunks(userId,filename,totalchunks):

    chunk_dir = os.path.join(Upload_DIR, str(userId), f"{filename}_chunks")

    output_path = os.path.join(Upload_DIR, str(userId), filename , f"final_{filename}")


    with open(output_path, "wb") as outfile:
            for i in range(totalchunks):
                chunk_path = os.path.join(chunk_dir, f"chunk_{i}")
                if not os.path.exists(chunk_path):
                    raise Exception(f"Missing chunk: {i}")

                with open(chunk_path, "rb") as chunk_file:
                    outfile.write(chunk_file.read())

    
    shutil.make_archive(os.path.join(Upload_DIR,str(userId),filename), "zip", os.path.join(Upload_DIR,str(userId),filename))

    file_size = os.path.getsize(os.path.join(Upload_DIR,str(userId),filename))

    try:
        Insert_File_Data = await InsertFileData(filename,str(file_size),userId)
    except Exception as e:
        print(e)
        shutil.rmtree(os.path.join(Upload_DIR,str(userId),filename))
        shutil.rmtree(os.path.join(Upload_DIR,str(userId),f"{filename}.zip"))
        raise Exception

    print(file_size)
    
    if os.path.isdir(chunk_dir):
        shutil.rmtree(chunk_dir)
    return output_path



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



@fileRouter.post("/upload_file")
async def UploadFileChunks(
    userId=Depends(Authenticatetoken),
    totalchunknumber:int = Form(...),
    currentChunk:int = Form(...),
    filename:str=Form(...),
    Chunk:UploadFile = File(...)
):
    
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



@fileRouter.post("/delete_file/{file_id}")
async def DeleteFileChunks(userId=Depends(Authenticatetoken)):
    pass
