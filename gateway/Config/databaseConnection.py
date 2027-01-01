from sqlmodel import create_engine,SQLModel,Field
import uuid
from Config.envconfig import Settings,get_settings
from datetime import datetime


class BlackListTokens(SQLModel,table=True):
    id:uuid.UUID = Field(default_factory=uuid.uuid4,primary_key=True)
    token:str


class FileDescModel(SQLModel,table=True):
    id:uuid.UUID = Field(default_factory=uuid.uuid4,primary_key=True)
    userId:uuid.UUID = Field(nullable=False)
    filename:str = Field(default="",unique=True)
    filesize:str = Field(default="")
    filepath:str = Field(default="")

class SuspendUser(SQLModel,table=True):
    id:uuid.UUID = Field(default_factory=uuid.uuid4,primary_key=True)
    userId:uuid.UUID = Field(nullable=False,unique=True)
    email:str = Field()
    account_status:str = Field(default="Suspended")
    mark_deleted_on:str = Field(default="")

class LoginSessions(SQLModel,table=True):
    id:uuid.UUID = Field(default_factory=uuid.uuid4,primary_key=True)
    email:str = Field(unique=True,nullable=False)
    RefreshToken: str = Field(default="",unique=True)


env:Settings = get_settings()

mysql_url = f"mysql+pymysql://{env.mysql_user}:{env.mysql_pass}@{env.mysql_host}/{env.mysql_db}"
engine = create_engine(mysql_url)


with engine.connect() as connection:
    print("Connection successful")




