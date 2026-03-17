from typing import List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg') 
import matplotlib.pyplot as plt
from fpdf import FPDF

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/recent", response_model=List[schemas.LogOut])
def get_recent_data(db: Session = Depends(get_db)):
    return crud.get_recent_reports(db)

@router.get("/pdf/{user_id}")
def generate_analytical_pdf(user_id: int, days: int = 0, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
        
    logs_db = crud.get_user_logs(db, user_id)
    user_data = {"nom": user.nom, "prenom": user.prenom}
    logs_data = []
    
    for l in logs_db:
        logs_data.append({
            "date": l.date.strftime("%Y-%m-%d"),
            "pas": l.pas,
            "calories": l.calories,
            "poids": float(l.poids) if l.poids else 0.0,
            "objectif_pas": l.objectif_pas,
            "objectif_calories": l.objectif_calories,
            "objectif_poids": float(l.objectif_poids) if l.objectif_poids else 70.0
        })

    if days > 0:
        cutoff = datetime.now().date() - timedelta(days=days)
        logs_data = [l for l in logs_data if datetime.strptime(l['date'], '%Y-%m-%d').date() >= cutoff]

    if not logs_data:
        return {"error": f"Aucune donnée sur les {days} derniers jours."}

    dates = [l['date'] for l in logs_data]
    pas = [int(l.get('pas') or 0) for l in logs_data]
    cal = [int(l.get('calories') or 0) for l in logs_data]
    poids = [l['poids'] for l in logs_data]
    
    obj_pas = int(logs_data[-1].get('objectif_pas') or 10000)
    obj_cal = int(logs_data[-1].get('objectif_calories') or 2000)
    obj_poids = logs_data[-1].get('objectif_poids')

    moyenne_pas = sum(pas) / len(pas)
    moyenne_cal = sum(cal) / len(cal)
    moyenne_poids = sum(poids) / len(poids)
    
    def create_graph(x_data, y_data, obj_val, title, color, filename, ylabel):
        plt.figure(figsize=(8, 4))
        plt.plot(x_data, y_data, marker='o', color=color, label="Réalisé")
        plt.axhline(y=obj_val, color='r', linestyle='--', label="Objectif")
        plt.title(title)
        plt.ylabel(ylabel)
        plt.legend()
        plt.xticks(rotation=45)
        plt.tight_layout()
        filepath = f"/tmp/{filename}_{user_id}.png"
        plt.savefig(filepath)
        plt.close() 
        return filepath

    periode_txt = f"{days} derniers jours" if days > 0 else "Toute la période"
    path_pas = create_graph(dates, pas, obj_pas, f"Évolution des Pas - {periode_txt}", '#22c55e', 'graph_pas', 'Pas')
    path_cal = create_graph(dates, cal, obj_cal, f"Calories Dépensées - {periode_txt}", '#f97316', 'graph_cal', 'Kcal')
    path_poids = create_graph(dates, poids, obj_poids, f"Évolution du Poids - {periode_txt}", '#8b5cf6', 'graph_poids', 'Kg')

    pdf = FPDF()
    nom_complet = f"{user_data.get('prenom')} {user_data.get('nom')}"

    # Page pour les pas
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.set_text_color(21, 128, 61)
    pdf.cell(200, 10, txt=f"Rapport Analytique - {nom_complet}", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", 'B', 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(200, 10, txt="1. Analyse des Pas", ln=True)
    pdf.set_font("Arial", '', 12)
    if moyenne_pas >= obj_pas:
        pdf.set_text_color(34, 197, 94)
        txt_pas = f"BRAVO ! L'objectif de {obj_pas} pas a ete atteint (moyenne de {int(moyenne_pas)} pas)."
    else:
        pdf.set_text_color(239, 68, 68)
        txt_pas = f"ATTENTION: Objectif de {obj_pas} pas NON ATTEINT. Moyenne : {int(moyenne_pas)} pas."
    pdf.cell(200, 10, txt=txt_pas, ln=True)
    pdf.image(path_pas, x=10, y=None, w=190)

    # Page pour les calories
    pdf.add_page()
    pdf.set_font("Arial", 'B', 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(200, 10, txt="2. Analyse des Calories Dépensées", ln=True)
    pdf.set_font("Arial", '', 12)
    if moyenne_cal >= obj_cal:
        pdf.set_text_color(34, 197, 94)
        txt_cal = f"EXCELLENT ! Objectif de {obj_cal} kcal depasse. Moyenne : {int(moyenne_cal)} kcal/jour."
    else:
        pdf.set_text_color(239, 68, 68)
        txt_cal = f"EFFORT REQUIS : Objectif de {obj_cal} kcal non atteint. Moyenne : {int(moyenne_cal)} kcal/jour."
    pdf.cell(200, 10, txt=txt_cal, ln=True)
    pdf.image(path_cal, x=10, y=None, w=190)

    # Page pour le poids
    pdf.add_page()
    pdf.set_font("Arial", 'B', 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(200, 10, txt="3. Analyse du Poids", ln=True)
    pdf.set_font("Arial", '', 12)
    if abs(moyenne_poids - obj_poids) <= (obj_poids * 0.05):
        pdf.set_text_color(34, 197, 94)
        txt_poids = f"PARFAIT ! Poids moyen ({round(moyenne_poids, 1)} kg) tres proche de l'objectif ({obj_poids} kg)."
    else:
        pdf.set_text_color(239, 68, 68)
        txt_poids = f"A SURVEILLER : Poids moyen de {round(moyenne_poids, 1)} kg pour un objectif de {obj_poids} kg."
    pdf.cell(200, 10, txt=txt_poids, ln=True)
    pdf.image(path_poids, x=10, y=None, w=190)

    pdf_path = f"/tmp/rapport_{user_id}.pdf"
    pdf.output(pdf_path)

    return FileResponse(pdf_path, filename=f"Rapport_{nom_complet.replace(' ', '_')}_{days}j.pdf")