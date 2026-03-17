from pydantic import BaseModel
from datetime import date
from typing import Optional, List
from decimal import Decimal

class SportifBase(BaseModel):
    nom: str
    prenom: str

class SportifCreate(SportifBase):
    pass

class SportifOut(SportifBase):
    id: int
    class Config:
        from_attributes = True

class LogBase(BaseModel):
    date: date
    calories: Optional[int] = None
    pas: Optional[int] = None
    poids: Optional[Decimal] = None
    objectif_poids: Optional[Decimal] = None
    objectif_pas: Optional[int] = None
    objectif_calories: Optional[int] = None

class LogCreate(LogBase):
    user_id: int  

class LogOut(LogBase):
    id: int
    user_id: int
    class Config:
        from_attributes = True

class KotlinSyncPayload(BaseModel):
    nom: str
    prenom: str
    date: date
    calories: Optional[int] = None
    pas: Optional[int] = None
    poids: Optional[Decimal] = None
    objectif_poids: Optional[Decimal] = None
    objectif_pas: Optional[int] = None
    objectif_calories: Optional[int] = None