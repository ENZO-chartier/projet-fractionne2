from nicegui import ui
import requests
import os
import time
from datetime import datetime, timedelta

# Configuration des URLs
API_URL = os.getenv("API_URL", "http://api:8000")
EXTERNAL_URL = "http://localhost:8000"

def safe_get(url, timeout=3):
    """Récupération sécurisée pour éviter le crash si l'API Docker démarre après le GUI"""
    try:
        res = requests.get(url, timeout=timeout)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        print(f"Connexion API en attente... ({url})")
    return None

def create_header():
    """Barre de navigation avec recherche intelligente"""
    ui.query('body').style('background-color: #f0fdf4;') 

    with ui.header().classes('justify-between items-center bg-[#bbf7d0] p-4 text-green-900 shadow-md'):
        ui.label('🌿 KLORI - Espace Coach').classes('text-2xl font-bold cursor-pointer').on('click', lambda: ui.navigate.to('/'))
        
        with ui.row().classes('items-center gap-2'):
            user_options = {}
            users = safe_get(f"{API_URL}/users/search")
            if users:
                for u in users:
                    user_options[u['id']] = f"{u['prenom']} {u['nom']}"

            ui.select(
                options=user_options, 
                with_input=True, 
                label='Rechercher un sportif...', 
                on_change=lambda e: ui.navigate.to(f"/user/{e.value}") if e.value else None
            ).classes('w-64 bg-white rounded')

@ui.page('/')
def home_page():
    create_header()
    with ui.column().classes('w-full max-w-5xl mx-auto mt-8'):
        ui.label('Derniers relevés').classes('text-h4 mb-4 text-green-900 font-bold')
        
        recent_data = safe_get(f"{API_URL}/reports/recent")
        
        if recent_data:
            with ui.grid(columns=3).classes('w-full gap-6'):
                for item in recent_data:
                    with ui.card().classes('bg-white shadow-lg border-t-4 border-green-500 w-full'):
                        user_id = item.get('user_id')
                        
                        u_data = safe_get(f"{API_URL}/users/{user_id}")
                        display_name = f"👤 {u_data['prenom']} {u_data['nom']}" if u_data else f"Sportif #{user_id}"

                        ui.label(display_name).classes('font-bold text-xl text-gray-800')
                        ui.label(f"Date : {item.get('date', 'Inconnue')}").classes('text-sm text-gray-500 mb-2')
                        
                        # Calcul des jauges
                        pas_val, pas_obj = int(item.get('pas') or 0), int(item.get('objectif_pas') or 10000)
                        pas_color = '#22c55e' if pas_val >= pas_obj * 0.95 else '#ef4444'
                        pas_pct = min(pas_val / pas_obj, 1.0) if pas_obj > 0 else 0.0
                        
                        cal_val, cal_obj = int(item.get('calories') or 0), int(item.get('objectif_calories') or 2000)
                        cal_color = '#22c55e' if cal_val >= cal_obj * 0.95 else '#ef4444'
                        cal_pct = min(cal_val / cal_obj, 1.0) if cal_obj > 0 else 0.0
                        
                        pds_val, pds_obj = float(item.get('poids') or 0.0), float(item.get('objectif_poids') or 70.0)
                        pds_color = '#22c55e' if abs(pds_val - pds_obj) <= pds_obj * 0.05 else '#ef4444'
                        pds_pct = min(pds_obj / pds_val if pds_val > pds_obj else pds_val / pds_obj, 1.0) if pds_val > 0 and pds_obj > 0 else 0.0

                        with ui.row().classes('w-full justify-around items-end mt-2 mb-4'):
                            for l, v, p, c, unit in [("Pas", pas_val, pas_pct, pas_color, ""), ("Kcal", cal_val, cal_pct, cal_color, ""), ("Poids", pds_val, pds_pct, pds_color, "kg")]:
                                with ui.column().classes('items-center gap-1'):
                                    ui.circular_progress(value=p, size='60px', color=c, show_value=False)
                                    ui.label(l).classes('font-bold text-xs text-gray-700 -mt-2')
                                    ui.label(f"{v}{unit}").classes('text-xs text-gray-500')

                        ui.button('Voir le détail', on_click=lambda u=user_id: ui.navigate.to(f"/user/{u}")).classes('w-full bg-green-600 text-white rounded shadow')
        else:
            with ui.column().classes('w-full items-center p-10'):
                ui.spinner(size='lg', color='green')
                ui.label("En attente de l'API...").classes('italic text-gray-500 mt-4')
                ui.button('Actualiser', on_click=ui.navigate.reload).classes('mt-2')

@ui.page('/user/{user_id}')
def user_page(user_id: int):
    create_header()
    with ui.column().classes('w-full max-w-5xl mx-auto mt-8'):
        name_label = ui.label("Chargement...").classes('text-h3 font-bold text-green-900 mb-2')
        period_filter = ui.select(['7 jours', '30 jours', 'Tout'], value='Tout', label='Filtrer par période').classes('w-48 bg-white')
        chart_container = ui.column().classes('w-full mt-4')

        user = safe_get(f"{API_URL}/users/{user_id}")
        if user:
            name_label.set_text(f"👤 {user['prenom']} {user['nom']}")

        def update_chart(e=None):
            chart_container.clear()
            logs = safe_get(f"{API_URL}/users/{user_id}/logs")
            if not logs:
                with chart_container: ui.label("Aucune donnée disponible.").classes('italic text-gray-500')
                return

            filtre_actuel = e.value if e else period_filter.value
            if filtre_actuel != 'Tout':
                days = 7 if '7' in str(filtre_actuel) else 30
                cutoff = datetime.now().date() - timedelta(days=days)
                logs = [l for l in logs if datetime.strptime(str(l['date']).split('T')[0], '%Y-%m-%d').date() >= cutoff]

            if not logs:
                with chart_container: ui.label("Aucune donnée sur cette période.").classes('italic text-gray-500 mt-4')
                return

            dates = [str(l['date']).split('T')[0] for l in logs]
            pas = [int(l.get('pas') or 0) for l in logs]
            cal = [int(l.get('calories') or 0) for l in logs]
            poids = [float(l.get('poids') or 0) for l in logs]
            
            last_log = logs[-1]
            obj_pas = int(last_log.get('objectif_pas') or 10000)
            obj_cal = int(last_log.get('objectif_calories') or 2000)
            obj_poids = float(last_log.get('objectif_poids') or 70.0)

            markline_config = lambda val: {'data': [{'yAxis': val, 'name': 'Objectif'}], 'lineStyle': {'color': 'red', 'type': 'dashed', 'width': 2}}

            with chart_container:
                ui.echart({
                    'title': {'text': 'Évolution des Pas'},
                    'tooltip': {'trigger': 'axis'},
                    'xAxis': {'type': 'category', 'data': dates},
                    'yAxis': {'type': 'value'},
                    'series': [{'name': 'Pas', 'type': 'bar', 'data': pas, 'color': '#3b82f6', 'markLine': markline_config(obj_pas)}]
                }).classes('w-full h-80 bg-white shadow-sm p-4 rounded mb-4')

                ui.echart({
                    'title': {'text': 'Calories Dépensées (kcal)'},
                    'tooltip': {'trigger': 'axis'},
                    'xAxis': {'type': 'category', 'data': dates},
                    'yAxis': {'type': 'value'},
                    'series': [{'name': 'Calories', 'type': 'line', 'data': cal, 'smooth': True, 'color': '#f97316', 'markLine': markline_config(obj_cal)}]
                }).classes('w-full h-80 bg-white shadow-sm p-4 rounded mb-4')

                ui.echart({
                    'title': {'text': 'Évolution du Poids (kg)'},
                    'tooltip': {'trigger': 'axis'},
                    'xAxis': {'type': 'category', 'data': dates},
                    'yAxis': {'type': 'value', 'min': 'dataMin'},
                    'series': [{'name': 'Poids', 'type': 'line', 'data': poids, 'smooth': True, 'color': '#8b5cf6', 'markLine': markline_config(obj_poids)}]
                }).classes('w-full h-80 bg-white shadow-sm p-4 rounded mb-4')

        period_filter.on_value_change(update_chart)
        update_chart()

        def download_pdf():
            days = 7 if '7' in period_filter.value else (30 if '30' in period_filter.value else 0)
            ui.download(f"{EXTERNAL_URL}/reports/pdf/{user_id}?days={days}")

        ui.button('📥 Exporter le rapport PDF analysé', on_click=download_pdf).classes('mt-4 w-full bg-green-700 text-white font-bold shadow-lg mb-10')

ui.run(title="KLORI Dashboard", host="0.0.0.0", port=8080)