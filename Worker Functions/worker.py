import asyncio
from bullmq import Worker
from utils.EmailFunction import EmailFunctionForQueue
from sqlmodel import SQLModel
from Config.dbConnection import engine


import os
import shutil


# For Email Function




# For Remove Function

def RemoveFilesFromTempUpload(path:str):
    try:
        shutil.rmtree(path=path)
        return "complete"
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
            result = RemoveFilesFromTempUpload(str(job.data["file_path"]))
            print("result--",result)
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