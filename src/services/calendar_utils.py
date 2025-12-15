from datetime import datetime, timedelta
import calendar

def get_month_calendar_buttons(year: int, month: int, selected_day: int = None):
    """
    Genera i bottoni per il calendario del mese specificato.
    Ritorna una lista di liste di InlineKeyboardButton pronta per Telegram.
    
    Args:
        year: Anno
        month: Mese (1-12)
        selected_day: Giorno selezionato (opzionale)
    
    Returns:
        Lista di liste di dati bottoni: [{"text": str, "callback": str}, ...]
    """
    today = datetime.now().date()
    current_year, current_month = today.year, today.month
    
    # Ottieni il calendario per il mese
    month_days = calendar.monthrange(year, month)
    num_days = month_days[1]
    first_weekday = month_days[0]  # 0=Lunedì, 6=Domenica
    
    buttons = []
    
    # Header: navigazione mesi
    month_name = calendar.month_name[month]
    
    # Calcola mese precedente e successivo
    if month > 1:
        prev_month, prev_year = month - 1, year
    else:
        prev_month, prev_year = 12, year - 1
    
    if month < 12:
        next_month, next_year = month + 1, year
    else:
        next_month, next_year = 1, year + 1
    
    # Header con frecce e mese/anno
    header = []
    
    # Freccia sinistra (disabilitata se siamo nel mese corrente o prima)
    if (year > current_year) or (year == current_year and month > current_month):
        header.append({"text": "◀️", "callback": f"cal_prev_{prev_year}_{prev_month}"})
    else:
        header.append({"text": "  ", "callback": "noop"})
    
    header.append({"text": f"{month_name} {year}", "callback": "noop"})
    
    # Freccia destra
    header.append({"text": "▶️", "callback": f"cal_next_{next_year}_{next_month}"})
    buttons.append(header)
    
    # Intestazione giorni della settimana
    days_header = [
        {"text": "L", "callback": "noop"},
        {"text": "M", "callback": "noop"},
        {"text": "M", "callback": "noop"},
        {"text": "G", "callback": "noop"},
        {"text": "V", "callback": "noop"},
        {"text": "S", "callback": "noop"},
        {"text": "D", "callback": "noop"},
    ]
    buttons.append(days_header)
    
    # Spazi vuoti per il primo giorno della settimana
    current_row = [{"text": " ", "callback": "noop"} for _ in range(first_weekday)]
    
    # Giorni del mese
    for day in range(1, num_days + 1):
        date_obj = datetime(year, month, day).date()
        
        # Disabilita giorni passati
        if date_obj < today:
            current_row.append({
                "text": "✕",
                "callback": "noop"
            })
        elif day == selected_day:
            current_row.append({
                "text": f"✓{day}",
                "callback": f"cal_select_{year}_{month}_{day}"
            })
        else:
            current_row.append({
                "text": str(day),
                "callback": f"cal_select_{year}_{month}_{day}"
            })
        
        # Nuova riga se domenica
        if len(current_row) == 7:
            buttons.append(current_row)
            current_row = []
    
    # Completa l'ultima riga se necessario
    if current_row:
        current_row.extend([{"text": " ", "callback": "noop"} for _ in range(7 - len(current_row))])
        buttons.append(current_row)
    
    # Button indietro
    buttons.append([{"text": "⬅️ Indietro", "callback": "cal_back"}])
    
    return buttons


def get_time_buttons(selected_date: str = None, selected_hour: str = None):
    """
    Genera i bottoni per la selezione dell'orario.
    Gli orari vanno dalle 8:00 alle 19:00 con intervalli di 30 minuti.
    
    Args:
        selected_date: Data selezionata in formato "YYYY-MM-DD"
        selected_hour: Ora selezionata in formato "HH:MM"
    
    Returns:
        Lista di liste di dati bottoni
    """
    buttons = []
    today = datetime.now().date()
    now = datetime.now()
    
    # Genera gli orari
    hours = []
    start_hour = 8
    end_hour = 19
    
    for hour in range(start_hour, end_hour + 1):
        for minute in [0, 30]:
            if hour == end_hour and minute > 0:
                break  # Non andare oltre le 19:00
            
            time_str = f"{hour:02d}:{minute:02d}"
            
            # Se è il giorno di oggi, disabilita orari passati
            disabled = False
            if selected_date:
                date_obj = datetime.strptime(selected_date, "%Y-%m-%d").date()
                if date_obj == today:
                    time_obj = datetime.strptime(f"{date_obj} {time_str}", "%Y-%m-%d %H:%M")
                    if time_obj <= now:
                        disabled = True
            
            if selected_hour == time_str:
                hours.append({
                    "text": f"✓{time_str}",
                    "callback": f"time_select_{time_str}"
                })
            elif disabled:
                hours.append({
                    "text": "✕",
                    "callback": "noop"
                })
            else:
                hours.append({
                    "text": time_str,
                    "callback": f"time_select_{time_str}"
                })
    
    # Organizza in righe di 4 button
    for i in range(0, len(hours), 4):
        buttons.append(hours[i:i+4])
    
    # Button indietro (torna al calendario)
    buttons.append([{"text": "⬅️ Indietro", "callback": "time_back"}])
    
    return buttons
