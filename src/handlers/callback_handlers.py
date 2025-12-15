from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.state_manager import clear_user_state, update_user_state, get_user_state
from services.n8n_client_mock import (
    get_order_by_id, 
    update_order_status,
    get_pending_orders,
    get_accepted_orders,
    get_planned_orders,
    get_completed_orders,
    save_orders
)
from ui.ui_manager import UIManager
from datetime import datetime


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id
    ui: UIManager = context.bot_data["ui"]

    # ===================================================================
    # 1️⃣ ACCEPT
    # ===================================================================
    if data.startswith("accept_"):
        order_id = data.split("_", 1)[1]
        order = get_order_by_id(order_id)
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return

        # Aggiorna lo status dell'ordine a "accepted"
        update_order_status(order_id, "accepted")
        
        # Ricarica l'ordine dal database per avere il nuovo status
        order = get_order_by_id(order_id)
        
        update_user_state(user_id, {"accepted_order": order_id})

        await ui.edit_after_accept(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_payload=order,
            has_history=False
        )
        return

    # ===================================================================
    # 2️⃣ REJECT
    # ===================================================================
    if data.startswith("reject_"):
        order_id = data.split("_", 1)[1]
        order = get_order_by_id(order_id)

        # Marca l'ordine come rifiutato
        update_order_status(order_id, "rejected")
        
        clear_user_state(user_id)

        await query.message.edit_text(
            text=(
                f"📦 *Ordine Rifiutato.*\n\n"
                f"ID: `{order['id']}`\n"
                f"Descrizione: {order['description']}\n\n"
                "Hai rifiutato questo incarico."
            ),
            parse_mode="Markdown"
        )
        return

    # ===================================================================
    # 3️⃣ PIANIFICA - Mostra calendario
    # ===================================================================
    if data.startswith("plan_"):
        order_id = data.split("_", 1)[1]
        order = get_order_by_id(order_id)
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return

        # Salva lo stato di pianificazione
        today = datetime.now().date()
        update_user_state(user_id, {
            "planning_order": order_id,
            "planning_message_id": query.message.message_id,
            "planning_step": "calendar",
            "planning_year": today.year,
            "planning_month": today.month
        })

        # Mostra il calendario nello stesso messaggio
        await ui.show_calendar(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            year=today.year,
            month=today.month,
            order_id=order_id
        )
        return

    # ===================================================================
    # 4️⃣ CALENDARIO - Mese precedente
    # ===================================================================
    if data.startswith("cal_prev_"):
        parts = data.split("_")
        prev_year = int(parts[2])
        prev_month = int(parts[3])
        
        state = get_user_state(user_id)
        order_id = state.get("planning_order")
        
        # Aggiorna lo stato
        update_user_state(user_id, {
            "planning_year": prev_year,
            "planning_month": prev_month
        })
        
        # Mostra il calendario aggiornato
        await ui.show_calendar(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            year=prev_year,
            month=prev_month,
            order_id=order_id
        )
        return

    # ===================================================================
    # 5️⃣ CALENDARIO - Mese successivo
    # ===================================================================
    if data.startswith("cal_next_"):
        parts = data.split("_")
        next_year = int(parts[2])
        next_month = int(parts[3])
        
        state = get_user_state(user_id)
        order_id = state.get("planning_order")
        
        # Aggiorna lo stato
        update_user_state(user_id, {
            "planning_year": next_year,
            "planning_month": next_month
        })
        
        # Mostra il calendario aggiornato
        await ui.show_calendar(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            year=next_year,
            month=next_month,
            order_id=order_id
        )
        return

    # ===================================================================
    # 6️⃣ CALENDARIO - Seleziona giorno
    # ===================================================================
    if data.startswith("cal_select_"):
        parts = data.split("_")
        selected_year = int(parts[2])
        selected_month = int(parts[3])
        selected_day = int(parts[4])
        
        state = get_user_state(user_id)
        order_id = state.get("planning_order")
        
        # Formatta la data in YYYY-MM-DD
        selected_date = f"{selected_year}-{selected_month:02d}-{selected_day:02d}"
        
        # Aggiorna lo stato con la data selezionata
        update_user_state(user_id, {
            "planning_step": "time",
            "planning_date": selected_date
        })
        
        # Mostra la selezione oraria nello stesso messaggio
        await ui.show_time_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            selected_date=selected_date,
            order_id=order_id
        )
        return

    # ===================================================================
    # 7️⃣ CALENDARIO - Indietro
    # ===================================================================
    if data == "cal_back":
        state = get_user_state(user_id)
        order_id = state.get("planning_order")
        order = get_order_by_id(order_id)
        
        # Torna ai dettagli dell'ordine
        clear_user_state(user_id)
        update_user_state(user_id, {"accepted_order": order_id})
        
        await ui.edit_after_accept(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_payload=order,
            has_history=False
        )
        return

    # ===================================================================
    # 8️⃣ ORARIO - Seleziona orario
    # ===================================================================
    if data.startswith("time_select_"):
        selected_time = data.split("_", 2)[2]  # Estrae HH:MM
        
        state = get_user_state(user_id)
        order_id = state.get("planning_order")
        selected_date = state.get("planning_date")
        planning_message_id = state.get("planning_message_id")
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Aggiorna lo status dell'ordine a "planned"
        update_order_status(order_id, "planned")
        
        # Salva lo stato con l'orario selezionato
        update_user_state(user_id, {
            "planning_step": "completed",
            "planning_time": selected_time,
            "planning_confirmed": True
        })
        
        # Disabilita i button del messaggio precedente (dettagli ordine)
        if planning_message_id and order:
            await ui.disable_order_details_buttons(
                chat_id=query.message.chat_id,
                message_id=planning_message_id,
                order=order
            )
        
        # Mostra il recap della pianificazione nello stesso messaggio (calendario)
        await ui.show_planning_recap(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_payload=order,
            selected_date=selected_date,
            selected_time=selected_time
        )
        return

    # ===================================================================
    # 9️⃣ ORARIO - Indietro (torna al calendario)
    # ===================================================================
    if data == "time_back":
        state = get_user_state(user_id)
        order_id = state.get("planning_order")
        planning_year = state.get("planning_year", datetime.now().year)
        planning_month = state.get("planning_month", datetime.now().month)
        
        # Torna al calendario
        update_user_state(user_id, {
            "planning_step": "calendar"
        })
        
        await ui.show_calendar(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            year=planning_year,
            month=planning_month,
            order_id=order_id
        )
        return

    # ===================================================================
    # 🔟 BACK - Gestisce il ritorno da qualsiasi stato
    # ===================================================================
    if data.startswith("back_") and not data.startswith("back_to_list_"):
        order_id = data.split("_", 1)[1]
        state = get_user_state(user_id)
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return

        # Caso: stavo pianificando → torno ai dettagli
        if "planning_order" in state:
            clear_user_state(user_id)
            update_user_state(user_id, {"accepted_order": order_id})

            await ui.edit_after_accept(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order_payload=order,
                has_history=False
            )
            return

        # Caso: ero nella schermata dopo accettazione → torno ad Accetta/Rifiuta
        if "accepted_order" in state:
            clear_user_state(user_id)

            buttons = [
                [
                    InlineKeyboardButton("✔️ Accetta", callback_data=f"accept_{order_id}"),
                    InlineKeyboardButton("❌ Rifiuta", callback_data=f"reject_{order_id}")
                ]
            ]

            await ui.safe_edit_message(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                text=(
                    f"📦 *Nuovo ordine ricevuto!*\n\n"
                    f"ID: `{order['id']}`\n"
                    f"Descrizione: {order['description']}\n\n"
                    "Accetti l'incarico?"
                ),
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode="Markdown"
            )
            return

        # Default: fallback allo start
        clear_user_state(user_id)

        buttons = [
            [
                InlineKeyboardButton("✔️ Accetta", callback_data=f"accept_{order_id}"),
                InlineKeyboardButton("❌ Rifiuta", callback_data=f"reject_{order_id}")
            ]
        ]

        await ui.safe_edit_message(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            text=(
                f"📦 *Nuovo ordine ricevuto!*\n\n"
                f"ID: `{order['id']}`\n"
                f"Descrizione: {order['description']}\n\n"
                "Accetti l'incarico?"
            ),
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        return

    # ===================================================================
    # 🔟 VISUALIZZA ORDINE DA LISTA
    # ===================================================================
    if data.startswith("view_order_all_"):
        # Visualizza ordine da "Stato degli ordini"
        order_id = data[15:]  # Estrae tutto dopo "view_order_all_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        # Conferma il clic e mostra dettagli generici per qualsiasi stato
        await query.answer()
        await ui.show_order_details_from_list(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order,
            category="all"
        )
        return

    if data.startswith("view_order_"):
        parts = data.split("_")
        category = parts[2]  # pending, accepted, planned, completed
        order_id = "_".join(parts[3:])  # order_id potrebbe avere underscore
        
        order = get_order_by_id(order_id)
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Salva la categoria nello stato per usarla quando si modifica l'ordine
        update_user_state(query.from_user.id, {"current_order_category": category})
        
        # Se è un ordine pianificato, mostra dettagli con button interventi/feedback
        if category == "planned":
            state = get_user_state(query.from_user.id)
            planning_date = state.get("planning_date")
            planning_time = state.get("planning_time")
            
            await ui.show_planned_order_details(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order=order,
                planning_date=planning_date,
                planning_time=planning_time
            )
        else:
            # Per ordini in attesa e da pianificare, mostra dettagli standard
            await ui.show_order_details_from_list(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order=order,
                category=category
            )
        return

    # ===================================================================
    # 1️⃣1️⃣ TORNA ALLA LISTA ORDINI
    # ===================================================================
    if data.startswith("back_to_list_"):
        try:
            category = data[13:]  # Estrae tutto dopo "back_to_list_"
            
            # Recupera la lista di ordini per categoria
            if category == "pending":
                orders = get_pending_orders(user_id)
            elif category == "accepted":
                orders = get_accepted_orders(user_id)
            elif category == "planned":
                orders = get_planned_orders(user_id)
            elif category == "completed":
                orders = get_completed_orders(user_id)
            elif category == "all":
                from services.n8n_client_mock import get_all_orders
                orders = get_all_orders(user_id)
            else:
                orders = []
            
            # Mappa category a titolo
            titles = {
                "pending": "⌛ *Ordini in attesa*",
                "accepted": "📦 *Ordini da pianificare*",
                "planned": "📅 *Sopralluoghi*",
                "completed": "✔️ *Attività terminate*",
                "all": "📊 *Stato degli ordini*"
            }
            
            # Prepara i button per gli ordini
            if not orders:
                text = f"{titles.get(category, 'Ordini')}\n\nNessun ordine in questa categoria."
                buttons = [
                    [InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")]
                ]
            else:
                buttons = []
                if category == "all":
                    # Per "all", usa una visualizzazione diversa con status
                    status_text = {
                        "new": "Nuovo",
                        "shown": "In attesa",
                        "accepted": "Accettato",
                        "planned": "Pianificato",
                        "completed": "Completato",
                        "rejected": "Rifiutato",
                        "suspended": "Sospeso",
                        "ko": "KO",
                        "ok": "OK"
                    }
                    
                    for order in orders:
                        order_id = order.get("id", "N/D")
                        city = order.get("city", "N/D")
                        status = order.get("status", "N/D")
                        status_label = status_text.get(status, status)
                        button_text = f"{order_id} - {city} - {status_label}"
                        buttons.append([
                            InlineKeyboardButton(
                                button_text,
                                callback_data=f"view_order_all_{order_id}"
                            )
                        ])
                else:
                    # Per altre categorie, formato standard
                    for order in orders:
                        order_id = order.get("id", "N/D")
                        city = order.get("city", "N/D")
                        button_text = f"📍 {order_id} - {city}"
                        buttons.append([
                            InlineKeyboardButton(
                                button_text,
                                callback_data=f"view_order_{category}_{order_id}"
                            )
                        ])
                
                buttons.append([
                    InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")
                ])
                text = f"{titles.get(category, 'Ordini')}\n\nSeleziona un ordine per visualizzare i dettagli:"
            
            # Edita il messaggio corrente per tornare alla lista
            await ui.safe_edit_message(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                text=text,
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"❌ Errore in back_to_list_: {e}")
            await query.answer(f"❌ Errore: {str(e)[:50]}", show_alert=True)
        return

    # ===================================================================
    # 1️⃣2️⃣ MENU PRINCIPALE - Visualizza le categorie
    # ===================================================================
    if data.startswith("menu_"):
        # Estrai la parte dopo "menu_"
        action = data[5:]  # tutto dopo "menu_"
        
        # CHIUDI il menu
        if action == "close":
            await query.message.delete()
            return
        
        # TORNA AL MENU
        if action == "back":
            await ui.safe_edit_message(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                text="📋 *Menù Principale*\n\nScegli cosa visualizzare:",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("📊 Stato degli ordini", callback_data="menu_all_orders")
                    ],
                    [
                        InlineKeyboardButton("⌛ Ordini in attesa", callback_data="menu_pending"),
                        InlineKeyboardButton("📦 Da pianificare", callback_data="menu_accepted")
                    ],
                    [
                        InlineKeyboardButton("📅 Sopralluoghi effettuati", callback_data="menu_planned"),
                        InlineKeyboardButton("✔️ Attività terminate", callback_data="menu_completed")
                    ],
                    [
                        InlineKeyboardButton("❌ Chiudi", callback_data="menu_close")
                    ]
                ]),
                parse_mode="Markdown"
            )
            return
        
        # MOSTRA STATO DI TUTTI GLI ORDINI
        user_id = query.from_user.id
        
        if action == "all_orders":
            from services.n8n_client_mock import get_all_orders
            orders = get_all_orders(user_id)
            await ui.show_all_orders_status(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                orders=orders
            )
            return
        
        # MOSTRA CATEGORIE SPECIFICHE
        if action == "pending":
            orders = get_pending_orders(user_id)
            title = "⌛ *Ordini in attesa*"
            category = "pending"
        elif action == "accepted":
            orders = get_accepted_orders(user_id)
            title = "📦 *Ordini da pianificare*"
            category = "accepted"
        elif action == "planned":
            orders = get_planned_orders(user_id)
            title = "📅 *Sopralluoghi*"
            category = "planned"
        elif action == "completed":
            orders = get_completed_orders(user_id)
            title = "✔️ *Attività terminate*"
            category = "completed"
        else:
            return
        
        # Prepara i button per gli ordini
        if not orders:
            text = f"{title}\n\nNessun ordine in questa categoria."
            buttons = [
                [InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")]
            ]
        else:
            buttons = []
            for order in orders:
                order_id = order.get("id", "N/D")
                city = order.get("city", "N/D")
                button_text = f"📍 {order_id} - {city}"
                buttons.append([
                    InlineKeyboardButton(
                        button_text,
                        callback_data=f"view_order_{category}_{order_id}"
                    )
                ])
            buttons.append([
                InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")
            ])
            text = f"{title}\n\nSeleziona un ordine per visualizzare i dettagli:"
        
        await ui.safe_edit_message(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        return
    # ===================================================================
    # 1️⃣3️⃣ AGGIUNGI INTERVENTI
    # ===================================================================
    if data.startswith("add_interventions_"):
        order_id = data.split("_", 2)[2]
        
        # Salva lo stato che stiamo aggiungendo interventi
        update_user_state(user_id, {
            "adding_interventions_order": order_id,
            "selected_interventions": []
        })
        
        # Mostra i button per selezionare gli interventi
        await ui.show_interventions_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id
        )
        return

    # ===================================================================
    # 1️⃣3️⃣ bis TOGGLE INTERVENTO
    # ===================================================================
    if data.startswith("toggle_intervention_"):
        intervention_id = data.split("_", 2)[2]
        state = get_user_state(user_id)
        selected = state.get("selected_interventions", [])
        order_id = state.get("adding_interventions_order")
        
        # Toggle l'intervento
        if intervention_id in selected:
            selected.remove(intervention_id)
        else:
            selected.append(intervention_id)
        
        # Aggiorna lo stato
        update_user_state(user_id, {"selected_interventions": selected})
        
        # Rirendi il messaggio con gli interventi aggiornati
        await ui.show_interventions_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id,
            selected_interventions=selected
        )
        return

    # ===================================================================
    # 1️⃣3️⃣ ter CONFERMA INTERVENTI
    # ===================================================================
    if data == "confirm_interventions":
        state = get_user_state(user_id)
        order_id = state.get("adding_interventions_order")
        selected_interventions = state.get("selected_interventions", [])
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Salva gli interventi nel database
        if selected_interventions:
            # Mappa gli ID agli interventi completi
            interventions_map = {
                "1": "Adeguamento dell'impianto elettrico esistente",
                "2": "Sostituzione o integrazione del quadro elettrico",
                "3": "Rifacimento o messa a norma delle linee elettriche"
            }
            interventi_aggiunti = [interventions_map.get(iid, iid) for iid in selected_interventions]
            
            # Aggiorna l'ordine con gli interventi
            from services.n8n_client_mock import save_mock_data, load_mock_data
            data = load_mock_data()
            if order_id in data.get("orders", {}):
                data["orders"][order_id]["interventi_aggiunti"] = interventi_aggiunti
                save_mock_data(data)
        
        # Ricaricare l'ordine con i nuovi interventi
        order = get_order_by_id(order_id)
        
        # Se viene da modifica esito, torna alla lista
        if state.get("adding_interventions_from_status_edit"):
            category = state.get("status_edit_category", "all")
            clear_user_state(user_id)
            await query.answer("✅ Esito aggiornato!")
            await ui.show_order_details_from_list(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order=order,
                category=category
            )
        else:
            # Altrimenti torna ai dettagli del sopralluogo
            planning_date = state.get("planning_date")
            planning_time = state.get("planning_time")
            
            await ui.show_planned_order_details(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order=order,
                planning_date=planning_date,
                planning_time=planning_time
            )
            
            # Pulisci lo stato
            clear_user_state(user_id)
        return

    # ===================================================================
    # 1️⃣3️⃣ quater TORNA INDIETRO DA INTERVENTI
    # ===================================================================
    if data == "back_from_interventions":
        state = get_user_state(user_id)
        order_id = state.get("adding_interventions_order")
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Torna ai dettagli del sopralluogo
        planning_date = state.get("planning_date")
        planning_time = state.get("planning_time")
        
        await ui.show_planned_order_details(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order,
            planning_date=planning_date,
            planning_time=planning_time
        )
        
        # Pulisci lo stato degli interventi
        clear_user_state(user_id)
        return


    # ===================================================================
    # 1️⃣4️⃣ AGGIUNGI FEEDBACK
    # ===================================================================
    if data.startswith("add_feedback_"):
        order_id = data[12:]  # Estrae tutto dopo "add_feedback_"
        
        # Mostra la selezione dello stato nel feedback
        await ui.show_feedback_status_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id
        )
        return

    # ===================================================================
    # 2️⃣0️⃣ MARCA ORDINE COME OK
    # ===================================================================
    if data.startswith("mark_ok_"):
        order_id = data[8:]  # Estrae tutto dopo "mark_ok_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Aggiorna lo status a "ok"
        update_order_status(order_id, "ok")
        
        # Mostra messaggio di conferma con bottone indietro
        text = (
            "✨ *Magnifico!*\n\n"
            "Abbiamo ricevuto il tuo feedback sul sopralluogo.\n"
            "A breve compileremo un preventivo e te lo comunicheremo al più presto!\n\n"
            "Per altri aggiornamenti puoi consultare il menù qui in basso.⬇️"
        )
        
        buttons = [
            [InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")]
        ]
        
        await ui.safe_edit_message(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        return

    # ===================================================================
    # 2️⃣1️⃣ MARCA ORDINE COME KO - Selezione motivazione
    # ===================================================================
    if data.startswith("mark_ko_"):
        order_id = data.split("_", 2)[2]
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Salva lo stato che stiamo selezionando motivazione KO
        # Salva anche che viene da "all" (Stato degli ordini)
        update_user_state(user_id, {
            "marking_ko_order": order_id,
            "marking_ko_from": "all"
        })
        
        # Mostra dropdown motivazioni
        await ui.show_ko_reason_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id
        )
        return

    # ===================================================================
    # 2️⃣2️⃣ SELEZIONA MOTIVAZIONE KO
    # ===================================================================
    if data.startswith("select_ko_reason_"):
        parts = data.split("_")
        reason_idx = int(parts[3])  # Indice della motivazione
        order_id = "_".join(parts[4:])  # order_id
        
        # Mappa delle motivazioni (stesso ordine di show_ko_reason_selection)
        reasons = [
            {"id": "ko_roof", "text": "Condizioni del tetto non idonee"},
            {"id": "ko_client", "text": "Ripensamento cliente"},
            {"id": "ko_extra", "text": "Necessità lavori aggiuntivi"},
            {"id": "ko_permits", "text": "Autorizzazioni mancanti"},
            {"id": "ko_other", "text": "Altro"}
        ]
        
        reason_text = reasons[reason_idx]["text"] if reason_idx < len(reasons) else "Altro"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Aggiorna lo status a "ko" con motivazione
        update_order_status(order_id, "ko")
        
        # Salva la motivazione nel JSON
        from services.n8n_client_mock import load_mock_data, save_mock_data
        data_store = load_mock_data()
        if order_id in data_store.get("orders", {}):
            data_store["orders"][order_id]["ko_reason"] = reason_text
            save_mock_data(data_store)
        
        # Mostra messaggio di conferma senza chiedere note
        text = (
            "😟 *Accidenti!*\n\n"
            "Abbiamo ricevuto il tuo feedback sul sopralluogo e lo abbiamo registrato come KO.\n\n"
            "Potrai vederne i dettagli nella sezione \"Stato degli ordini\" nel menù principale."
        )
        
        # Determina dove tornare basato sullo stato
        state = get_user_state(user_id)
        from_location = state.get("marking_ko_from", "all")
        edit_status_category = state.get("edit_status_category")
        
        if from_location == "planned":
            # Torna alla lista dei sopralluoghi pianificati
            back_button_data = "back_to_list_planned_"
            back_button_text = "⬅️ Torna alla lista"
        elif edit_status_category:
            # Tornando da modifica esito in Stato degli ordini
            back_button_data = f"back_to_list_{edit_status_category}"
            back_button_text = "⬅️ Torna alla lista"
        else:
            # Torna a Stato degli ordini (default)
            back_button_data = "back_to_list_all"
            back_button_text = "⬅️ Torna alla lista"
        
        buttons = [
            [InlineKeyboardButton(back_button_text, callback_data=back_button_data)]
        ]
        
        await ui.safe_edit_message(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        
        # Pulisci lo stato
        clear_user_state(user_id)
        return

    # ===================================================================
    # 2️⃣3️⃣ MARCA ORDINE COME SOSPESO - Selezione motivazione
    # ===================================================================
    if data.startswith("mark_suspended_"):
        order_id = data.split("_", 2)[2]
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Salva lo stato che stiamo selezionando motivazione Sospeso
        # Traccia da dove viene il mark_suspended (from Stato degli ordini)
        update_user_state(user_id, {
            "marking_suspended_order": order_id,
            "marking_suspended_from": "all"
        })
        
        # Mostra dropdown motivazioni
        await ui.show_suspended_reason_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id
        )
        return

    # ===================================================================
    # 2️⃣4️⃣ SELEZIONA MOTIVAZIONE SOSPESO
    # ===================================================================
    if data.startswith("select_suspended_reason_"):
        parts = data.split("_")
        reason_idx = int(parts[3])  # Index-based extraction
        order_id = "_".join(parts[4:])  # order_id potrebbe avere underscore
        
        # Lista ordinata delle motivazioni (deve corrispondere a show_suspended_reason_selection)
        reasons = [
            {"id": "susp_landscape", "text": "Paesaggistica"},
            {"id": "susp_permits", "text": "Autorizzazioni condominiali"},
            {"id": "susp_extra", "text": "Valutazione lavori extra"},
            {"id": "susp_availability", "text": "Indisponibilità cliente"},
            {"id": "susp_refurb", "text": "Ristrutturazione in corso"},
            {"id": "susp_other", "text": "Altro"}
        ]
        
        # Validazione
        order = get_order_by_id(order_id)
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        if reason_idx < 0 or reason_idx >= len(reasons):
            await query.answer("❌ Motivazione non valida", show_alert=True)
            return
        
        reason_text = reasons[reason_idx]["text"]
        
        # Aggiorna lo stato dell'ordine
        order["status"] = "suspended"
        order["suspended_reason"] = reason_text
        save_orders([order])
        
        # Mostra il messaggio di conferma personalizzato
        confirmation_msg = (
            f"⏸️ *Ordine In Sospeso*\n\n"
            f"Abbiamo ricevuto il tuo feedback sul sopralluogo e lo abbiamo registrato come In Sospeso.\n\n"
            f"Motivo: {reason_text}\n\n"
            f"Potrai vederne i dettagli nella sezione *Stato degli ordini* nel menù principale."
        )
        
        buttons = [
            [InlineKeyboardButton("🏠 Menu principale", callback_data="menu_back")]
        ]
        
        await ui.safe_edit_message(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            text=confirmation_msg,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        
        # Ripulisci lo stato
        clear_user_state(user_id)
        return

    # ===================================================================
    # 2️⃣5️⃣ TORNA ALLA LISTA SOPRALLUOGHI
    # ===================================================================
    if data.startswith("back_to_list_planned_"):
        order_id = data[20:]  # Estrae tutto dopo "back_to_list_planned_"
        
        # Recupera la lista di ordini pianificati
        orders = get_planned_orders(user_id)
        orders = get_planned_orders(user_id)
        
        # Mappa category a titolo
        title = "📅 *Sopralluoghi*"
        category = "planned"
        
        # Prepara i button per gli ordini
        if not orders:
            text = f"{title}\n\nNessun ordine in questa categoria."
            buttons = [
                [InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")]
            ]
        else:
            buttons = []
            for order in orders:
                order_id = order.get("id", "N/D")
                city = order.get("city", "N/D")
                button_text = f"📍 {order_id} - {city}"
                buttons.append([
                    InlineKeyboardButton(
                        button_text,
                        callback_data=f"view_order_{category}_{order_id}"
                    )
                ])
            buttons.append([
                InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")
            ])
            text = f"{title}\n\nSeleziona un ordine per visualizzare i dettagli:"
        
        # Edita il messaggio corrente per tornare alla lista
        await ui.safe_edit_message(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        return

    # ===================================================================
    # 2️⃣5️⃣ bis TORNA AI DETTAGLI SOPRALLUOGO (da motivazioni)
    # ===================================================================
    if data.startswith("back_to_planned_") and not data.startswith("back_to_list_planned_"):
        order_id = data[15:]  # Estrae tutto dopo "back_to_planned_"
        state = get_user_state(user_id)
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        planning_date = state.get("planning_date")
        planning_time = state.get("planning_time")
        
        await ui.show_planned_order_details(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order,
            planning_date=planning_date,
            planning_time=planning_time
        )
        return

    # ===================================================================
    # 2️⃣5️⃣ ter TORNA AI DETTAGLI SOPRALLUOGO (vecchio handler)
    # ===================================================================
    if data == "back_to_planned_":
        state = get_user_state(user_id)
        # Questo handler non dovrebbe essere mai raggiunto ora

    # ===================================================================
    # 2️⃣6️⃣ FEEDBACK - MARCA COME OK
    # ===================================================================
    if data.startswith("feedback_mark_ok_"):
        order_id = data[17:]  # Estrae tutto dopo "feedback_mark_ok_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Aggiorna lo status a "ok"
        update_order_status(order_id, "ok")
        
        # Ricarica l'ordine
        order = get_order_by_id(order_id)
        
        # Torna ai dettagli
        state = get_user_state(user_id)
        planning_date = state.get("planning_date")
        planning_time = state.get("planning_time")
        
        await ui.show_planned_order_details(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order,
            planning_date=planning_date,
            planning_time=planning_time
        )
        return

    # ===================================================================
    # 2️⃣7️⃣ FEEDBACK - MARCA COME KO
    # ===================================================================
    if data.startswith("feedback_mark_ko_"):
        order_id = data[17:]  # Estrae tutto dopo "feedback_mark_ko_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Salva lo stato che stiamo selezionando motivazione KO
        # Salva anche che viene da "planned" (lista sopralluoghi)
        update_user_state(user_id, {
            "marking_ko_order": order_id,
            "marking_ko_from": "planned"
        })
        
        # Mostra dropdown motivazioni
        await ui.show_ko_reason_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id
        )
        return

    # ===================================================================
    # 2️⃣8️⃣ FEEDBACK - MARCA COME SOSPESO
    # ===================================================================
    if data.startswith("feedback_mark_suspended_"):
        order_id = data[24:]  # Estrae tutto dopo "feedback_mark_suspended_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.message.reply_text("Ordine non trovato.")
            return
        
        # Salva lo stato che stiamo selezionando motivazione Sospeso
        # Traccia che viene dal feedback flow (sopralluoghi pianificati)
        update_user_state(user_id, {
            "marking_suspended_order": order_id,
            "marking_suspended_from": "planned"
        })
        
        # Mostra dropdown motivazioni
        await ui.show_suspended_reason_selection(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id
        )
        return
    
    # ===================================================================
    # 2️⃣8️⃣ MODIFICA CONTATTI
    # ===================================================================
    if data.startswith("edit_contacts_"):
        order_id = data[14:]  # Estrae tutto dopo "edit_contacts_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        await query.answer()
        await ui.show_edit_contacts_menu(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order
        )
        return
    
    # ===================================================================
    # 2️⃣9️⃣ MODIFICA CAMPO CONTATTO
    # ===================================================================
    if data.startswith("edit_contact_"):
        parts = data.split("_")
        field = parts[2]  # name, phone, email, address, city
        order_id = "_".join(parts[3:])
        
        order = get_order_by_id(order_id)
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        # Salva nello stato che stiamo editando
        field_labels = {
            "name": "👤 Nome cliente",
            "phone": "☎️ Telefono",
            "email": "📧 Email",
            "address": "🏠 Indirizzo",
            "city": "🏘️ Città"
        }
        
        update_user_state(query.from_user.id, {
            "editing_field": field,
            "editing_order": order_id,
            "editing_message_id": query.message.message_id
        })
        
        await query.answer()
        await ui.prompt_for_contact_value(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order_id=order_id,
            field_label=field_labels.get(field, field)
        )
        return
    
    # ===================================================================
    # 3️⃣0️⃣ TORNA A MODIFICA CONTATTI
    # ===================================================================
    if data.startswith("back_to_edit_contacts_"):
        order_id = data[22:]
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        await query.answer()
        await ui.show_edit_contacts_menu(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order
        )
        return
    
    # ===================================================================
    # 3️⃣1️⃣ MODIFICA DATA PIANIFICAZIONE
    # ===================================================================
    if data.startswith("edit_date_"):
        order_id = data[10:]  # Estrae tutto dopo "edit_date_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        await query.answer()
        await ui.show_edit_date_menu(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order
        )
        return
    
    # ===================================================================
    # 3️⃣2️⃣ MODIFICA INTERVENTI
    # ===================================================================
    if data.startswith("edit_interventions_"):
        order_id = data[19:]  # Estrae tutto dopo "edit_interventions_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        # Prendi la categoria dal messaggio precedente (stata tracciata quando è stato mostrato)
        state = get_user_state(query.from_user.id)
        category = state.get("current_order_category", "all")
        
        # Salva lo stato per la modifica degli interventi
        update_user_state(query.from_user.id, {
            "editing_interventions_order": order_id,
            "editing_interventions": order.get("interventi_aggiunti", []),
            "editing_interventions_from_category": category
        })
        
        await query.answer()
        await ui.show_edit_interventions_menu(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order
        )
        return
    
    # ===================================================================
    # 3️⃣3️⃣ TOGGLE INTERVENTO IN EDIT
    # ===================================================================
    if data.startswith("toggle_edit_intervention_"):
        parts = data.split("_")
        intervention_id = parts[3]
        order_id = "_".join(parts[4:])
        
        state = get_user_state(query.from_user.id)
        editing_interventions = state.get("editing_interventions", [])
        
        if intervention_id in editing_interventions:
            editing_interventions.remove(intervention_id)
        else:
            editing_interventions.append(intervention_id)
        
        order = get_order_by_id(order_id)
        if order:
            # Aggiorna l'ordine temporaneamente nello stato
            update_user_state(query.from_user.id, {
                "editing_interventions": editing_interventions
            })
            
            # Ricrea il menu con la selezione aggiornata
            order["interventi_aggiunti"] = editing_interventions
            await query.answer()
            await ui.show_edit_interventions_menu(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order=order
            )
        return
    
    # ===================================================================
    # 3️⃣4️⃣ CONFERMA MODIFICA INTERVENTI
    # ===================================================================
    if data.startswith("confirm_edit_interventions_"):
        order_id = data[27:]
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        state = get_user_state(query.from_user.id)
        editing_interventions = state.get("editing_interventions", [])
        category = state.get("editing_interventions_from_category", "all")
        
        # Aggiorna l'ordine con i nuovi interventi
        order["interventi_aggiunti"] = editing_interventions
        
        # Salva nel file di storage
        save_orders([order])
        
        # Ripulisci lo stato
        clear_user_state(query.from_user.id)
        
        # Torna ai dettagli dell'ordine con la categoria corretta
        await query.answer("✅ Interventi aggiornati!")
        await ui.show_order_details_from_list(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order,
            category=category
        )
        return
    
    # ===================================================================
    # 3️⃣5️⃣ MODIFICA ESITO/STATUS
    # ===================================================================
    if data.startswith("edit_status_"):
        order_id = data[12:]  # Estrae tutto dopo "edit_status_"
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        await query.answer()
        await ui.show_edit_status_menu(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order
        )
        return
    
    # ===================================================================
    # 3️⃣6️⃣ IMPOSTA NUOVO STATUS IN EDIT
    # ===================================================================
    if data.startswith("set_edit_status_"):
        parts = data.split("_")
        new_status = parts[3]
        order_id = "_".join(parts[4:])
        
        order = get_order_by_id(order_id)
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        state = get_user_state(query.from_user.id)
        category = state.get("current_order_category", "all")
        
        # Se il nuovo status è KO, richiedi la motivazione
        if new_status == "ko":
            update_user_state(user_id, {
                "marking_ko_order": order_id,
                "marking_ko_from": "all",
                "edit_status_category": category
            })
            
            await ui.show_ko_reason_selection(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order_id=order_id
            )
            return
        
        # Se il nuovo status è Sospeso, richiedi la motivazione
        if new_status == "suspended":
            update_user_state(user_id, {
                "marking_suspended_order": order_id,
                "marking_suspended_from": "all",
                "edit_status_category": category
            })
            
            await ui.show_suspended_reason_selection(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order_id=order_id
            )
            return
        
        # Per OK, aggiorna lo status e mostra schermata interventi
        if new_status == "ok":
            update_order_status(order_id, new_status)
            order = get_order_by_id(order_id)
            
            # Salva lo stato per l'aggiunta interventi da modifica esito
            update_user_state(user_id, {
                "adding_interventions_order": order_id,
                "selected_interventions": order.get("interventi_aggiunti", []),
                "adding_interventions_from_status_edit": True,
                "status_edit_category": category
            })
            
            await ui.show_interventions_selection(
                chat_id=query.message.chat_id,
                message_id=query.message.message_id,
                order_id=order_id
            )
            return
    
    # ===================================================================
    # 3️⃣7️⃣ TORNA AI DETTAGLI ORDINE DA MODIFICA
    # ===================================================================
    if data.startswith("back_to_order_details_all_"):
        order_id = data[26:]
        order = get_order_by_id(order_id)
        
        if not order:
            await query.answer("❌ Ordine non trovato", show_alert=True)
            return
        
        state = get_user_state(query.from_user.id)
        category = state.get("current_order_category", "all")
        
        await query.answer()
        await ui.show_order_details_from_list(
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            order=order,
            category=category
        )
        return