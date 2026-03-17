from sqlalchemy.orm import Session
from . import models, schemas

def get_user(db: Session, user_id: int):
    return db.query(models.Sportif).filter(models.Sportif.id == user_id).first()

def get_user_by_name(db: Session, nom: str, prenom: str):
    return db.query(models.Sportif).filter(models.Sportif.nom == nom, models.Sportif.prenom == prenom).first()

def create_user(db: Session, user: schemas.SportifCreate):
    db_user = models.Sportif(nom=user.nom, prenom=user.prenom)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def search_users(db: Session, q: str = None):
    if q: 
        return db.query(models.Sportif).filter((models.Sportif.nom.ilike(f"%{q}%")) | (models.Sportif.prenom.ilike(f"%{q}%"))).all()
    return db.query(models.Sportif).all()

def sync_log(db: Session, log_data: schemas.LogCreate):
    existing_log = db.query(models.LogJournalier).filter(
        models.LogJournalier.user_id == log_data.user_id, 
        models.LogJournalier.date == log_data.date
    ).first()
    
    if existing_log:
        # Ici, tout ce qui est dans le IF doit être décalé
        for key, value in log_data.model_dump().items(): 
            setattr(existing_log, key, value) # Décalé par rapport au FOR
        db.commit()   # Décalé par rapport au IF
        db.refresh(existing_log) # Décalé par rapport au IF
        return existing_log
        
    # Si le log n'existe pas, on sort du IF et on crée
    new_log = models.LogJournalier(**log_data.model_dump())
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return new_log

def get_user_logs(db: Session, user_id: int):
    return db.query(models.LogJournalier).filter(models.LogJournalier.user_id == user_id).order_by(models.LogJournalier.date.asc()).all()

def get_recent_reports(db: Session):
    logs = db.query(models.LogJournalier).distinct(models.LogJournalier.user_id).order_by(models.LogJournalier.user_id, models.LogJournalier.date.desc()).all()
    logs.sort(key=lambda x: x.date, reverse=True)
    return logs