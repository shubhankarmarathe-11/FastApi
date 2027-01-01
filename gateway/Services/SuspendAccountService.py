
from sqlmodel import Session,select
from Config.databaseConnection import SuspendUser,engine
from datetime import datetime
import uuid





async def VerifyAccountStatus(email:str):
    with Session(engine) as session:
        query = select(SuspendUser).where(SuspendUser.email==email,SuspendUser.account_status=="Suspended")
        result = session.exec(query)
        got_one = result.first()
        session.close()

    return got_one

async def MarkAccountSuspend(UserId:str,email:str):
    Insert = SuspendUser(email=email,userId=uuid.UUID(UserId));
    with Session(engine) as session:
        session.add(Insert)
        session.commit()
        session.close()

    return "account suspended"

async def MarkAccountDelete(email:str):
    with Session(engine) as session:
        query = select(SuspendUser).where(SuspendUser.email==email)
        result = session.exec(query)
        got_one = result.first()
        got_one.account_status = "Deleted"
        got_one.mark_deleted_on = datetime.now()


        session.add(got_one)
        session.commit()
        session.refresh(got_one)

    return "Account Deleted"

