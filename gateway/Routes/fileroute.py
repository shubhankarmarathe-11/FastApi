import os
import shutil
from fastapi import APIRouter,Depends,Form,File,UploadFile,HTTPException
from Routes.router import Authenticatetoken
from starlette import status
from datetime import datetime

userId = ""
Upload_DIR = "../temp_upload"

fileRouter = APIRouter(
    prefix="/api/file"
)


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
    if os.path.isdir(chunk_dir):
        shutil.rmtree(chunk_dir)
    return output_path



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
        result = await CombineChunks(userId,filename,totalchunknumber)
        print(result)

    
    raise HTTPException(
        status_code=status.HTTP_200_OK,
        detail="uploaded"
    )



@fileRouter.post("/delete_file/{file_id}")
async def DeleteFileChunks(userId=Depends(Authenticatetoken)):
    pass
