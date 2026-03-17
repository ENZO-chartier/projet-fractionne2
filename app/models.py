from sqlalchemy import Column, Integer, String, Date, Numeric, ForeignKey, UniqueConstraint
from .database import Base

class Sportif(Base):
    __tablename__ = "sportifs"
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(50), nullable=False)
    prenom = Column(String(50), nullable=False)

class LogJournalier(Base):
    __tablename__ = "logs_journaliers"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("sportifs.id"), nullable=False)
    date = Column(Date, nullable=False)
    calories = Column(Integer)
    pas = Column(Integer)
    poids = Column(Numeric)
    objectif_poids = Column(Numeric)
    objectif_pas = Column(Integer)
    objectif_calories = Column(Integer)
    __table_args__ = (UniqueConstraint('user_id', 'date', name='uq_user_date'),)