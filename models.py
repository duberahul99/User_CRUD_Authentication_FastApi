from sqlalchemy import Column, Integer, String, Identity
from databased import Base

class User(Base):
    __tablename__ = "users"

    userID = Column(Integer, Identity(start=1001), primary_key=True)
    userName = Column(String(100), nullable=False)
    email = Column(String(50), nullable=False, unique=True) 
    password = Column(String(200), nullable=False)
