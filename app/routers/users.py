from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from .. import crud, schemas
from ..database import get_db

router = APIRouter(tags=["users"])

#@router.post("/users", response_model=schemas.SportifOut)
#def create_user(user: schemas.SportifCreate, db: Session = Depends(get_db)):
#    db_user = crud.get_user_by_name(db, nom=user.nom, prenom=user.prenom)
#    if db_user:
#        return db_user
#    return crud.create_user(db=db, user=user)

@router.post("/sync", response_model=schemas.LogOut)
def sync_daily_data(payload: schemas.KotlinSyncPayload, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_name(db, nom=payload.nom, prenom=payload.prenom)
    if not db_user:
        new_user = schemas.SportifCreate(nom=payload.nom, prenom=payload.prenom)
        db_user = crud.create_user(db=db, user=new_user)
    
    log_data_dict = payload.model_dump(exclude={"nom", "prenom"})
    log_data_dict["user_id"] = db_user.id
    log_create = schemas.LogCreate(**log_data_dict)
    return crud.sync_log(db=db, log_data=log_create)

@router.get("/users/search", response_model=List[schemas.SportifOut])
def search_users(q: str = Query(None), db: Session = Depends(get_db)):
    return crud.search_users(db, q)

@router.get("/users/{user_id}", response_model=schemas.SportifOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    return db_user

@router.get("/users/{user_id}/logs", response_model=List[schemas.LogOut])
def get_user_logs(user_id: int, db: Session = Depends(get_db)):
    return crud.get_user_logs(db, user_id=user_id)