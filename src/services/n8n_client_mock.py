import json
import os
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOCK_FILE = os.path.join(BASE_DIR, "..", "storage", "n8n_mock_storage.json")

MOCK_FILE = os.path.abspath(MOCK_FILE)

def load_mock_data():
    if not os.path.exists(MOCK_FILE):
        print(f"File {MOCK_FILE} non trovato!")
        return {"users": {}, "orders": {}}
    with open(MOCK_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def get_orders_for_user(user_id: int):
    data = load_mock_data()
    user_id_str = str(user_id)
    order_ids = data.get("users", {}).get(user_id_str, [])
    orders = data.get("orders", {})
    
    # Filtra ordini disponibili (status == "new", non ancora mostrati)
    available_orders = [
        orders[oid] for oid in order_ids 
        if oid in orders and orders[oid].get("status") == "new"
    ]
    
    return available_orders

def get_next_random_order_for_user(user_id: int):
    """
    Restituisce un ordine casuale non ancora accettato.
    Mantiene una sequenza casuale nello stato per non proporre gli stessi ordini
    finché non sono stati tutti proposti una volta.
    """
    from services.state_manager import get_user_state, update_user_state
    
    available_orders = get_orders_for_user(user_id)
    
    if not available_orders:
        return None
    
    user_state = get_user_state(user_id)
    available_order_ids = [order['id'] for order in available_orders]
    
    # Se la sequenza non esiste o è vuota, creane una nuova casuale
    if "order_sequence" not in user_state or not user_state.get("order_sequence"):
        shuffled_ids = available_order_ids.copy()
        random.shuffle(shuffled_ids)
        update_user_state(user_id, {
            "order_sequence": shuffled_ids,
            "sequence_index": 0
        })
        user_state = get_user_state(user_id)
    
    # Se l'indice supera la lunghezza della sequenza, ricrea una nuova sequenza
    sequence_index = user_state.get("sequence_index", 0)
    order_sequence = user_state.get("order_sequence", [])
    
    if sequence_index >= len(order_sequence):
        # Ricrea la sequenza
        shuffled_ids = available_order_ids.copy()
        random.shuffle(shuffled_ids)
        update_user_state(user_id, {
            "order_sequence": shuffled_ids,
            "sequence_index": 0
        })
        sequence_index = 0
        order_sequence = shuffled_ids
    
    # Ottieni l'ordine corrente dalla sequenza
    current_order_id = order_sequence[sequence_index]
    
    # Se l'ordine non è più disponibile (è stato accettato da poco), salta al prossimo
    if current_order_id not in available_order_ids:
        update_user_state(user_id, {"sequence_index": sequence_index + 1})
        # Richiama ricorsivamente per ottenere il prossimo ordine
        return get_next_random_order_for_user(user_id)
    
    # Aggiorna l'indice per la prossima chiamata
    update_user_state(user_id, {"sequence_index": sequence_index + 1})
    
    # Restituisci l'ordine
    order_data = load_mock_data().get("orders", {}).get(current_order_id)
    return order_data

def get_random_order_for_user(user_id: int):
    """Restituisce un ordine casuale non ancora accettato, o None se nessuno disponibile"""
    available_orders = get_orders_for_user(user_id)
    
    if not available_orders:
        return None
    
    return random.choice(available_orders)

def get_order_by_id(order_id: str):
    data = load_mock_data()
    return data.get("orders", {}).get(order_id)

def update_order_status(order_id: str, status: str):
    """Aggiorna lo status di un ordine (es: 'new' -> 'accepted')"""
    data = load_mock_data()
    if order_id in data.get("orders", {}):
        data["orders"][order_id]["status"] = status
        save_mock_data(data)
        return True
    return False

def save_mock_data(data):
    """Salva i dati nel file mock storage"""
    os.makedirs(os.path.dirname(MOCK_FILE), exist_ok=True)
    with open(MOCK_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def save_orders(orders_dict):
    """Salva gli ordini nel file mock storage. 
    Accetta un dizionario di ordini o una lista di ordini."""
    data = load_mock_data()
    
    # Se è una lista, aggiorna solo gli ordini specificati
    if isinstance(orders_dict, list):
        for order in orders_dict:
            if "id" in order:
                data["orders"][order["id"]] = order
    else:
        # Se è un dizionario, sostituisce tutti gli ordini
        data["orders"] = orders_dict
    
    save_mock_data(data)

def add_user_if_not_exists(user_id: int):
    """Aggiunge un nuovo utente con ordine di prova se non esiste"""
    data = load_mock_data()
    user_id_str = str(user_id)
    
    if user_id_str not in data.get("users", {}):
        if "users" not in data:
            data["users"] = {}
        data["users"][user_id_str] = ["TEST-001"]
        save_mock_data(data)

def get_orders_by_status(user_id: int, status: str):
    """Restituisce tutti gli ordini dell'utente con uno stato specifico"""
    data = load_mock_data()
    user_id_str = str(user_id)
    order_ids = data.get("users", {}).get(user_id_str, [])
    orders = data.get("orders", {})
    
    return [
        orders[oid] for oid in order_ids
        if oid in orders and orders[oid].get("status") == status
    ]

def get_pending_orders(user_id: int):
    """Ordini in attesa (shown - non ancora accettati, già proposti all'utente)"""
    data = load_mock_data()
    user_id_str = str(user_id)
    order_ids = data.get("users", {}).get(user_id_str, [])
    orders = data.get("orders", {})
    
    return [
        orders[oid] for oid in order_ids
        if oid in orders and orders[oid].get("status") == "shown"
    ]

def get_accepted_orders(user_id: int):
    """Ordini accettati (da pianificare)"""
    return get_orders_by_status(user_id, "accepted")

def get_planned_orders(user_id: int):
    """Ordini pianificati (sopralluoghi effettuati)"""
    return get_orders_by_status(user_id, "planned")

def get_completed_orders(user_id: int):
    """Ordini completati (attività terminate)"""
    return get_orders_by_status(user_id, "completed")

def get_all_orders(user_id: int):
    """Restituisce gli ordini assegnati all'utente, escludendo quelli con status 'new'"""
    data = load_mock_data()
    user_id_str = str(user_id)
    order_ids = data.get("users", {}).get(user_id_str, [])
    orders = data.get("orders", {})
    
    return [
        orders[oid] for oid in order_ids
        if oid in orders and orders[oid].get("status") != "new"
    ]