import asyncio
from bullmq import Worker
from utils.EmailFunction import EmailFunctionForQueue
from sqlmodel import SQLModel,Session,select
from Config.dbConnection import engine,FileDescModel,SuspendUser,ClientDetails
from Config.envConfig import Settings,get_settings
from Config.redisConnection import redisConnect
import uuid
import datetime


import os
import shutil
from pathlib import Path


def worker_failure_email_draft(job_id, user_id, error):

    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    html = f"""
    <h2>⚠️ Worker Job Failed</h2>
    <p><b>Job ID:</b> {job_id}</p>
    <p><b>User ID:</b> {user_id}</p>
    <p><b>Status:</b> FAILED</p>
    <p><b>Timestamp:</b> {timestamp}</p>
    <hr>
    <h3>Error Details</h3>
    <pre>{error}</pre>
    """

    return html




# For Remove Function


def RemoveFilesFromTempUpload(path:str,UserId:str,job):
    try:

        if not Path(path).is_dir():
            return "complete"

        shutil.rmtree(path=path)
        return "complete"
    except Exception as e:
        print(e)
        html = worker_failure_email_draft(job.id,job.data["userId"],e)
        
        result = EmailFunctionForQueue("Worker Job Failed Alert",html,"shubhankarsourabhmarathe@gmail.com","worker_fail","")
        raise


def RemoveFilesFromDB(UserId:str,job):

    try:
        with Session(engine) as session:
            query = select(FileDescModel).where(FileDescModel.userId == uuid.UUID(UserId))
            result = session.exec(query)

            got_all = result.all()

            for users in got_all:
                session.delete(users)

            session.commit()
            session.close()

        return "completed"

    except Exception as e:
        print(e)
        html = worker_failure_email_draft(job.id,job.data["userId"],e)
    
        result = EmailFunctionForQueue(job.data["subject"],html,"shubhankarsourabhmarathe@gmail.com","worker_fail","")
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
            remove_files_from_folder= RemoveFilesFromTempUpload(str(job.data["file_path"]),str(job.data["userId"]),job)
            remove_files_from_db= RemoveFilesFromDB(str(job.data["userId"]),job)
                
            with Session(engine) as session:
                query1 = select(SuspendUser).where(SuspendUser.userId == uuid.UUID(str(job.data["userId"])))
                query2 = select(ClientDetails).where(ClientDetails.id == uuid.UUID(str(job.data["userId"])))

                result_q1 = session.exec(query1)

                # logic for query one
                got_one_q1 = result_q1.one()
                got_one_q1.account_status = "Deleted"
                got_one_q1.mark_deleted_on = datetime.datetime.now()
        
                # logic for query two
                result_q2 = session.exec(query2)
                got_one_q2 = result_q2.one()

                session.add(got_one_q1) 
                
                session.delete(got_one_q2)

                session.commit()
                
                session.refresh(got_one_q1)
        
                session.close()
        

            print("result--",remove_files_from_folder)
            print("result--",remove_files_from_db)
            print(f"Job {job.id} completed")
        
    except Exception as e:

        print(f"Job {job.id} failed: {str(e)}")

        html = worker_failure_email_draft(job.id,job.data["userId"],e)

        result = EmailFunctionForQueue(job.data["subject"],html,"shubhankarsourabhmarathe@gmail.com","worker_fail","")

        raise

async def runQueueWorker():
    env:Settings = get_settings();

    try:
        print("PING:", redisConnect.ping(), flush=True)
    except Exception as e:
        print("REDIS ERROR:", repr(e), flush=True)
        raise

    SQLModel.metadata.create_all(engine)
    worker = Worker("Workers",Process,{"concurrency":100,"connection":{
        "host": env.redis_host,
        "port": env.redis_port
    }})

    try:
        await asyncio.Event().wait()
    finally:
        await worker.close();



if __name__ == "__main__":
    asyncio.run(runQueueWorker())