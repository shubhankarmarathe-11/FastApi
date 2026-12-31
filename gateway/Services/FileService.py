import os
import shutil
from sqlmodel import Session,select,func
from Config.databaseConnection import FileDescModel,engine
import uuid
from fastapi.encoders import jsonable_encoder
from Config.envconfig import Settings,get_settings


env:Settings = get_settings()

# Upload_DIR = "/data/temp_upload"
Upload_DIR = env.upload_dir




async def InsertFileData(filename:str,fileSize:str,UserId:str,file_path:str):
    print("Insertfiledata--0",UserId)
    Insert = FileDescModel(filename=filename,filesize=fileSize,userId=uuid.UUID(UserId),filepath=file_path)

    with Session(engine) as session:
        session.add(Insert)
        session.commit()
        session.close()

async def GetFileCount(UserId:str):

    with Session(engine) as session:
        query = select(func.count()).select_from(FileDescModel).where(FileDescModel.userId == uuid.UUID(UserId))
        execute_it = session.exec(query)
        result = execute_it.one();
        session.close();

    return result



async def GetFileStoreData(UserId:str):

    with Session(engine) as session:
        query = select(FileDescModel).where(FileDescModel.userId == uuid.UUID(UserId))
        execute_it = session.exec(query)
        result = execute_it.all()

        session.close();

    return jsonable_encoder(result)





async def GetFileStoreDataFromId(file_id:str):

    with Session(engine) as session:
        query = select(FileDescModel).where(FileDescModel.id == uuid.UUID(file_id))
        execute_it = session.exec(query)
        result = execute_it.one()

        session.close();

    return result


async def DeleteActualFile(UserId:str,filename:str):
    try:
        shutil.rmtree(os.path.join(Upload_DIR,str(UserId),filename))
        os.remove(os.path.join(Upload_DIR,str(UserId),f"{filename}.zip"))
        return "done"
    except Exception as e:
        print(e)
        raise Exception

async def DeleteFileData_db(UserId:str,FileId:str):
    with Session(engine) as session:
        query = select(FileDescModel).where(FileDescModel.userId == uuid.UUID(UserId)).where(FileDescModel.id == uuid.UUID(FileId))
        execute_it = session.exec(query)
        result = execute_it.one();
        try:
            await DeleteActualFile(UserId=UserId,filename=str(result.filename))
        except Exception as e:
            print(e)
            session.close()
            raise Exception

        session.delete(result)
        session.commit()
        session.close()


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

    file_size = os.path.getsize(os.path.join(Upload_DIR,str(userId),f"{filename}.zip"))
    file_path = os.path.join(Upload_DIR,str(userId),filename)
    try:
        Insert_File_Data = await InsertFileData(filename,str(file_size),userId,file_path)
    except Exception as e:
        print(e)
        shutil.rmtree(os.path.join(Upload_DIR,str(userId),filename))
        shutil.rmtree(os.path.join(Upload_DIR,str(userId),f"{filename}.zip"))
        raise Exception

    print(file_size)
    
    if os.path.isdir(chunk_dir):
        shutil.rmtree(chunk_dir)
    return output_path
