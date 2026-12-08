from sqlmodel import Field,SQLModel, create_engine
import uuid
from Config.envConfig import Settings,get_settings

class EmailLogs(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4,primary_key=True)
    emailTo: str
    type: str
    clientIp: str | None = None
    in_retry: bool
    createAt: str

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


class ClientDetails(SQLModel,table=True):
    id: uuid.UUID =Field(default_factory=uuid.uuid4,primary_key=True)
    username: str
    email: str = Field(unique=True)
    password: str 
    role: str = Field(default="customer")
    sub: str = Field(default="")
    picture: str = Field(default="")
    createdAt: str
    emailVerified:bool = Field(default=False)

env:Settings = get_settings()
mysql_url = f"mysql+pymysql://{env.mysql_user}:{env.mysql_pass}@{env.mysql_host}/{env.mysql_db}"
engine = create_engine(mysql_url)

with engine.connect() as connection:
    print("Connection successful")


