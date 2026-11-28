from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import hash_password, verify_password, create_token, get_current_user
from database import Base, engine, get_db
from models import Buku, User

Base.metadata.create_all(bind=engine)
app = FastAPI(title="OmahTI Backend Assignment")


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=72)


class BukuIn(BaseModel):
    judul: str = Field(min_length=1, max_length=200)
    penulis: str = Field(min_length=1, max_length=100)


class BukuOut(BukuIn):
    id: int
    owner_id: int
    model_config = {"from_attributes": True}


# ---------- Auth ----------
@app.post("/register", status_code=201)
def register(data: UserIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=409, detail="Username sudah dipakai")
    user = User(username=data.username, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    return {"pesan": "Registrasi berhasil"}


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Username atau password salah")
    return {"access_token": create_token(user.username), "token_type": "bearer"}


# ---------- Buku ----------
@app.get("/buku", response_model=list[BukuOut])
def lihat_semua(db: Session = Depends(get_db)):
    return db.query(Buku).all()


@app.get("/buku/{buku_id}", response_model=BukuOut)
def lihat_satu(buku_id: int, db: Session = Depends(get_db)):
    buku = db.get(Buku, buku_id)
    if not buku:
        raise HTTPException(status_code=404, detail="Buku tidak ditemukan")
    return buku


@app.post("/buku", response_model=BukuOut, status_code=201)
def tambah(
    data: BukuIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    buku = Buku(**data.model_dump(), owner_id=user.id)
    db.add(buku)
    db.commit()
    db.refresh(buku)
    return buku


@app.put("/buku/{buku_id}", response_model=BukuOut)
def ubah(
    buku_id: int,
    data: BukuIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    buku = db.get(Buku, buku_id)
    if not buku:
        raise HTTPException(status_code=404, detail="Buku tidak ditemukan")
    if buku.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Bukan buku milikmu")
    buku.judul = data.judul
    buku.penulis = data.penulis
    db.commit()
    db.refresh(buku)
    return buku


@app.delete("/buku/{buku_id}", status_code=204)
def hapus(
    buku_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    buku = db.get(Buku, buku_id)
    if not buku:
        raise HTTPException(status_code=404, detail="Buku tidak ditemukan")
    if buku.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Bukan buku milikmu")
    db.delete(buku)
    db.commit()