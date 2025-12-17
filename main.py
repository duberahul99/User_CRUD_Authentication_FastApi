from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from contextlib import asynccontextmanager
from schema import UserCreate, UserOut, UserUpdate
from jose import jwt, JWTError
from databased import Base, engine, get_db
from models import User
import auth

# ------------------ APP STARTUP ------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(lifespan=lifespan)

# ------------------ AUTH ------------------
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user

# ------------------ REGISTER ------------------
@app.post("/users", response_model=UserOut)
async def create_user(data: UserCreate, db: AsyncSession = Depends(get_db)):
    user = User(
        userName=data.userName,
        email=data.email,
        password=auth.hash_password(data.password)
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

# ------------------ LOGIN ------------------
@app.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalars().first()

    if not user or not auth.verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = auth.create_token({"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}

# ------------------ GET USERS ------------------
@app.get("/users", response_model=list[UserOut])
async def get_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(User).where(User.email.isnot(None))
    )
    return result.scalars().all()


# ------------------ GET USER BY ID ------------------
@app.get("/users/{userID}", response_model=UserOut)
async def get_user(
    userID: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(User).where(User.userID == userID))
    user = result.scalars().first()

    if not user:
        raise HTTPException(404, "User not found")

    return user

# ------------------ UPDATE USER (SAFE) ------------------
@app.put("/users/{userID}", response_model=UserOut)
async def update_user(
    userID: int,
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(User).where(User.userID == userID)
    )
    user = result.scalars().first()

    #  HARD STOP if user does not exist
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    #  prevent empty update
    if data.userName is None and data.email is None:
        raise HTTPException(
            status_code=400,
            detail="At least one field must be provided"
        )

    #  update existing user only
    if data.userName is not None:
        user.userName = data.userName

    if data.email is not None:
        user.email = data.email

    await db.commit()
    await db.refresh(user)
    return user


# ------------------ DELETE USER ------------------
@app.delete("/users/{userID}")
async def delete_user(
    userID: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(User).where(User.userID == userID))
    user = result.scalars().first()

    if not user:
        raise HTTPException(404, "User not found")

    await db.delete(user)
    await db.commit()
    return {"message": "User deleted successfully"}
