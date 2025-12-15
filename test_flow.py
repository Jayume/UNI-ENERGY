#!/usr/bin/env python3
"""Test flow: simula il comportamento del bot"""

import sys
sys.path.insert(0, 'src')

from services.n8n_client_mock import get_all_orders, get_order_by_id

user_id = "834196739"

print("=" * 50)
print("TEST: Stato degli ordini flow")
print("=" * 50)

# Step 1: Carica la lista degli ordini
print("\n1️⃣ Carica lista 'Stato degli ordini'")
orders = get_all_orders(user_id)
print(f"   Ordini carichi: {len(orders)}")
for order in orders:
    print(f"   - {order.get('id')}: {order.get('city')} ({order.get('status')})")

# Step 2: Simula il clic su un ordine
if orders:
    selected_order = orders[0]
    order_id = selected_order.get('id')
    print(f"\n2️⃣ Clicca su ordine: {order_id}")
    
    # Genera il callback_data come farebbe il bot
    callback_data = f"view_order_all_{order_id}"
    print(f"   Callback: {callback_data}")
    
    # Step 3: Il gestore view_order_all_ estrae l'order_id
    extracted_id = callback_data[15:]
    print(f"   Extracted ID: {extracted_id}")
    
    # Step 4: Il gestore carica l'ordine
    loaded_order = get_order_by_id(extracted_id)
    if loaded_order:
        print(f"   ✅ Ordine trovato: {loaded_order.get('id')}")
    else:
        print(f"   ❌ Ordine NON trovato!")
    
    # Step 5: Simula tornare indietro
    print(f"\n3️⃣ Clic 'Torna alla lista'")
    callback_data2 = "back_to_list_all"
    category = callback_data2[13:]
    print(f"   Categoria estratta: {category}")
    
    # Step 6: Ricarica la lista
    orders2 = get_all_orders(user_id)
    print(f"   Ordini ricaricati: {len(orders2)}")
    for order in orders2:
        print(f"   - {order.get('id')}: {order.get('city')} ({order.get('status')})")
    
    # Step 7: Clicca di nuovo sullo stesso ordine
    print(f"\n4️⃣ Clicca di nuovo su: {order_id}")
    callback_data3 = f"view_order_all_{order_id}"
    extracted_id3 = callback_data3[15:]
    loaded_order3 = get_order_by_id(extracted_id3)
    if loaded_order3:
        print(f"   ✅ Ordine trovato: {loaded_order3.get('id')}")
    else:
        print(f"   ❌ Ordine NON trovato!")

print("\n" + "=" * 50)
