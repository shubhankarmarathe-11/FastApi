import asyncio
from bullmq import Worker
from utils.EmailFunction import EmailFunctionForQueue
from sqlmodel import SQLModel,Session,select
from Config.dbConnection import engine,FileDescModel,SuspendUser,ClientDetails
import uuid
import datetime


import os
import shutil





# For Remove Function

def RemoveFilesFromTempUpload(path:str):
    try:
        shutil.rmtree(path=path)
        return "complete"
    except Exception as e:
        print(e)
        raise


def RemoveFilesFromDB(UserId:str):

    try:
        with Session(engine) as session:
            query = select(FileDescModel).where(FileDescModel.userId == uuid.UUID(UserId))
            result = session.exec(query)

            got_all = result.all()

            for users in got_all:
                session.delete(users)

            session.commit()
            session.close()

        with Session(engine) as session:
            query = select(ClientDetails).where(ClientDetails.id == uuid.UUID(UserId))
            result = session.exec(query)

            got_one = result.one()

            session.delete(got_one)

            session.commit()
            session.close();
        

        with Session(engine) as session:
            query = select(SuspendUser).where(SuspendUser.userId == uuid.UUID(UserId))
            result = session.exec(query)

            got_one = result.one()

            got_one.account_status = "Deleted"
            got_one.mark_deleted_on = datetime.datetime.now()

            session.add(got_one)
            session.commit()
            session.refresh(got_one)

            session.close()

        return "completed"

    except Exception as e:
        print(e)
        raise



async def Process(job,token):
    try:
        print(f"Processing Job: {job.id}")
        print(f"Attempt: {job.attemptsMade}")

        # to send email 
        if job.name == "emails":
            result = EmailFunctionForQueue(job.data["subject"],job.data["html"],job.data["email"],job.data["type"],job.data["client_ip"])
            print("result--",result)
            print(f"Job {job.id} completed")

            return result

        # to delete physical files

        if job.name == "remove_files":
            remove_files_from_folder= RemoveFilesFromTempUpload(str(job.data["file_path"]))
            remove_files_from_db= RemoveFilesFromDB(str(job.data["userId"]))

            print("result--",remove_files_from_folder)
            print("result--",remove_files_from_db)
            print(f"Job {job.id} completed")
        
    except Exception as e:

        print(f"Job {job.id} failed: {str(e)}")

        raise

async def runQueueWorker():
    SQLModel.metadata.create_all(engine)
    worker = Worker("Workers",Process,{"concurrency":100})

    try:
        await asyncio.Event().wait()
    finally:
        await worker.close();


if __name__ == "__main__":
    asyncio.run(runQueueWorker())