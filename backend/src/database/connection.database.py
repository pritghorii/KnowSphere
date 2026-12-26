
import os

from dotenv import load_dotenv

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import sessionmaker


load_dotenv()


DATABASE_URL = os.environ["DATABASE_URL"]



engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)



SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)



class Base(DeclarativeBase):
    pass



def init_db():

    from backend.database.models import models

    Base.metadata.create_all(bind=engine)
