from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
import telegram.error

class UIManager:
    def __init__(self, bot):
        self.bot = bot
        # Menu permanente - solo il button "Menù"
        self.permanent_menu = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton("📋 Menù")]
            ],
            resize_keyboard=True,
            is_persistent=True,
            selective=False
        )

    # ============================================================
    #  SAFE EDIT (elimina per sempre l'errore "Message is not modified")
    # ============================================================
    async def safe_edit_message(self, chat_id, message_id, text, reply_markup, parse_mode="Markdown"):
        try:
            return await self.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=text,
                parse_mode=parse_mode,
                reply_markup=reply_markup
            )
        except telegram.error.BadRequest as e:
            if "Message is not modified" in str(e):
                return
            else:
                raise

    # ============================================================
    # 1️⃣ MESSAGGIO INIZIALE – Accetta / Rifiuta
    # ============================================================
    async def send_new_order_message(self, chat_id, order):
        text = (
            f"📦 *Nuovo ordine ricevuto!*\n\n"
            f"ID: `{order['id']}`\n"
            f"Descrizione: {order['description']}\n"
            f"Luogo: {order['city']}\n\n"
            "Accetti l'incarico?"
        )

        buttons = [
            [
                InlineKeyboardButton("✔️ Accetta", callback_data=f"accept_{order['id']}"),
                InlineKeyboardButton("❌ Rifiuta", callback_data=f"reject_{order['id']}")
            ]
        ]

        return await self.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
            reply_to_message_id=None
        )

    # ============================================================
    # 2️⃣ DOPO ACCETTAZIONE
    # ============================================================
    async def edit_after_accept(self, chat_id, message_id, order_payload, has_history: bool):
        order_id = order_payload.get("id", "N/D")
        desc = order_payload.get("description", "")
        customer = order_payload.get("customer_name", "")
        address = order_payload.get("address", "")
        recapito = order_payload.get("phone", "")
        email = order_payload.get("email")

        text = (
            f"📦 *Nuovo ordine ricevuto e accettato!*\n\n"
            f"ID: `{order_id}`\n"
            f"Descrizione: {desc}\n\n"
            f"*Dettagli cliente per l'ordine n {order_id}.*\n\n"
            f"Nome Cliente: {customer}\n"
            f"Luogo Intervento: {address}\n"
            f"Recapito telefonico: {recapito}\n"
            f"Email: {email}\n\n"
            "📞*Contatta il tuo cliente*📞\n"
            "pianifica il tuo sopralluogo e comunicalo a noi!"
        )

        buttons = [
                [InlineKeyboardButton("📆 Pianifica", callback_data=f"plan_{order_id}")],
                [InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_{order_id}")]
            ]

        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 3️⃣ SCHERMATA DI PIANIFICAZIONE
    # ============================================================
    async def edit_plan_step(self, chat_id, message_id, order_id):
        
        text = (
            "📅 *Inserisci la data e ora del sopralluogo*\n\n"
            "Formato richiesto:\n"
            "`gg/mm/aaaa hh:mm`"
        )

        buttons = [
            [InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_details_{order_id}")]
        ]

        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 4️⃣ TORNA INDIETRO AI DETTAGLI ORDINE
    # ============================================================
    async def edit_back_to_order_details(self, chat_id, message_id, order_payload):
        """Identica alla schermata dopo accettazione (senza cambiare testo)"""

        return await self.edit_after_accept(
            chat_id=chat_id,
            message_id=message_id,
            order_payload=order_payload,
            has_history=False
        )

    # ============================================================
    # 5️⃣ MOSTRA CALENDARIO
    # ============================================================
    async def show_calendar(self, chat_id, message_id, year: int, month: int, order_id: str):
        """Mostra il calendario per la selezione della data nello STESSO messaggio"""
        from services.calendar_utils import get_month_calendar_buttons
        
        buttons_data = get_month_calendar_buttons(year, month)
        
        # Converti da dati a InlineKeyboardButton
        buttons = []
        for row in buttons_data:
            button_row = []
            for btn_data in row:
                button_row.append(InlineKeyboardButton(btn_data["text"], callback_data=btn_data["callback"]))
            buttons.append(button_row)
        
        text = f"📅 *Seleziona il giorno per l'ordine N. {order_id}*"
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 6️⃣ MOSTRA SELEZIONE ORARIO
    # ============================================================
    async def show_time_selection(self, chat_id, message_id, selected_date: str, order_id: str):
        """Mostra la selezione degli orari nello STESSO messaggio"""
        from services.calendar_utils import get_time_buttons
        from datetime import datetime
        
        buttons_data = get_time_buttons(selected_date)
        
        # Converti da dati a InlineKeyboardButton
        buttons = []
        for row in buttons_data:
            button_row = []
            for btn_data in row:
                button_row.append(InlineKeyboardButton(btn_data["text"], callback_data=btn_data["callback"]))
            buttons.append(button_row)
        
        # Formatta la data per il testo
        date_obj = datetime.strptime(selected_date, "%Y-%m-%d")
        formatted_date = date_obj.strftime("%d/%m/%Y")
        
        text = f"🕐 *Seleziona l'orario per il {formatted_date}*\n\n*Ordine N. {order_id}*"
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 7️⃣ MOSTRA RECAP PIANIFICAZIONE (torna al messaggio originale)
    # ============================================================
    async def show_planning_recap(self, chat_id, message_id, order_payload, selected_date: str, selected_time: str):
        """Mostra il recap della pianificazione"""
        from datetime import datetime
        
        order_id = order_payload.get("id", "N/D")
        desc = order_payload.get("description", "")
        customer = order_payload.get("customer_name", "")
        address = order_payload.get("address", "")
        phone = order_payload.get("phone", "")
        email = order_payload.get("email", "")
        
        # Formatta data e ora
        date_obj = datetime.strptime(selected_date, "%Y-%m-%d")
        formatted_date = date_obj.strftime("%d/%m/%Y")
        
        text = (
            f"📦 *Ordine N {order_id} preso in carico!*\n\n ✅"

            f"*ID:* `{order_id}`\n"
            f"*Descrizione Intervento:* {desc}\n\n"
            f"👤*Nome Cliente:* {customer}\n"
            f"📍*Luogo Intervento:* {address}\n"
            f"📅 *Data e Ora:* {formatted_date} alle {selected_time}\n\n"
            f"☎️*Recapito telefonico:* {phone}\n"
            f"📧*Email:* {email}\n\n"
            
	    f"Tienici aggiornati inserendo il feedback del sopralluogo!\n\n"
	    f"In basso, sotto la barra di inserimento di testo, potrai visualizzare il menù degli ordini.⬇️"	 

        )
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            None,
            parse_mode="Markdown"
        )

    # ============================================================
    # 🆕 MOSTRA MENU PRINCIPALE
    # ============================================================
    async def show_main_menu(self, chat_id):
        """Mostra il menu principale con i button in inline keyboard + chiudi"""
        text = "📋 *Menù Principale*\n\nScegli cosa visualizzare:"
        
        buttons = [
            [
                InlineKeyboardButton("📊 Stato degli ordini", callback_data="menu_all_orders")
            ],
            [
                InlineKeyboardButton("⌛ Ordini in attesa", callback_data="menu_pending"),
                InlineKeyboardButton("📦 Da pianificare", callback_data="menu_accepted")
            ],
            [
                InlineKeyboardButton("📅 Sopralluoghi", callback_data="menu_planned"),
                InlineKeyboardButton("✔️ Attività terminate", callback_data="menu_completed")
            ],
            [
                InlineKeyboardButton("❌ Chiudi", callback_data="menu_close")
            ]
        ]
        
        return await self.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons)
        )

    # ============================================================
    # 8️⃣ LISTA ORDINI PER CATEGORIA
    # ============================================================
    async def show_orders_list(self, chat_id, message_id, orders, title, category):
        """Mostra una lista di ordini come button (categoria: pending, accepted, planned, completed)"""
        if not orders:
            text = f"{title}\n\nNessun ordine in questa categoria."
            return await self.bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode="Markdown",
                reply_markup=None
            )

        # Crea button per ogni ordine (ID e Luogo)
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

        # Aggiungi button "indietro" per tornare al menu
        buttons.append([
            InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")
        ])

        text = f"{title}\n\nSeleziona un ordine per visualizzare i dettagli:"

        return await self.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons)
        )

    # ============================================================
    # 9️⃣ VISUALIZZA DETTAGLI ORDINE DA LISTA
    # ============================================================
    async def show_order_details_from_list(self, chat_id, message_id, order, category):
        """Mostra i dettagli di un ordine dalla lista"""
        order_id = order.get("id", "N/D")
        desc = order.get("description", "")
        customer = order.get("customer_name", "")
        address = order.get("address", "")
        phone = order.get("phone", "")
        email = order.get("email", "")
        city = order.get("city", "")
        status = order.get("status", "N/D")
        
        # Mappa stati a emoji e label
        status_map = {
            "new": "🆕 Nuovo",
            "shown": "⏳ In attesa",
            "accepted": "✅ Accettato",
            "planned": "📅 Pianificato",
            "completed": "✔️ Completato",
            "rejected": "❌ Rifiutato",
            "suspended": "⏸️ Sospeso",
            "ko": "❌ KO",
            "ok": "✅ OK"
        }
        status_label = status_map.get(status, status)

        text = (
            f"📦 *Dettagli ordine N. {order_id}*\n\n"
            f"*Descrizione:* {desc}\n"
            f"*Luogo:* {city}\n"
            f"*Indirizzo:* {address}\n\n"
            f"👤*Cliente:* {customer}\n"
            f"☎️*Telefono:* {phone}\n"
            f"📧*Email:* {email}\n\n"
            f"*Stato:* {status_label}"
        )
        
        # Se lo stato è KO, aggiungi la motivazione
        if status == "ko":
            ko_reason = order.get("ko_reason", "Non specificato")
            text += f"\n*Motivo KO:* {ko_reason}"
        
        # Se lo stato è suspended, aggiungi la motivazione
        if status == "suspended":
            suspended_reason = order.get("suspended_reason", "Non specificato")
            text += f"\n*Motivo sospensione:* {suspended_reason}"
        
        # Se ci sono interventi aggiunti, mostrali
        interventi_aggiunti = order.get("interventi_aggiunti", [])
        if interventi_aggiunti:
            interventi_map = {
                "manutenzione": "🔧 Manutenzione",
                "controllo": "📋 Controllo",
                "pulizia": "🧹 Pulizia"
            }
            text += "\n\n*Interventi aggiunti:*"
            for intervento in interventi_aggiunti:
                label = interventi_map.get(intervento, intervento)
                text += f"\n• {label}"

        buttons = []
        
        # Mostra bottoni diversi basandosi sullo stato
        if status == "ko":
            # Stato KO → solo "Modifica esito" e "Indietro"
            buttons.append([
                InlineKeyboardButton("📊 Modifica esito", callback_data=f"edit_status_{order_id}")
            ])
        elif status == "suspended":
            # Stato Sospeso → "Modifica contatti", "Modifica esito", "Indietro"
            buttons.append([
                InlineKeyboardButton("✏️ Modifica contatti", callback_data=f"edit_contacts_{order_id}")
            ])
            buttons.append([
                InlineKeyboardButton("📊 Modifica esito", callback_data=f"edit_status_{order_id}")
            ])
        elif status == "ok":
            # Stato OK → "Modifica contatti", "Modifica interventi", "Modifica esito", "Indietro"
            buttons.append([
                InlineKeyboardButton("✏️ Modifica contatti", callback_data=f"edit_contacts_{order_id}")
            ])
            buttons.append([
                InlineKeyboardButton("🔧 Modifica interventi", callback_data=f"edit_interventions_{order_id}")
            ])
            buttons.append([
                InlineKeyboardButton("📊 Modifica esito", callback_data=f"edit_status_{order_id}")
            ])
        elif status == "planned":
            # Stato Pianificato → "Modifica contatti", "Modifica data", "Indietro"
            buttons.append([
                InlineKeyboardButton("✏️ Modifica contatti", callback_data=f"edit_contacts_{order_id}")
            ])
            buttons.append([
                InlineKeyboardButton("📅 Modifica data", callback_data=f"edit_date_{order_id}")
            ])
        elif status == "accepted":
            # Stato Accettato → "Modifica contatti", "Pianifica", "Indietro"
            buttons.append([
                InlineKeyboardButton("✏️ Modifica contatti", callback_data=f"edit_contacts_{order_id}")
            ])
            buttons.append([
                InlineKeyboardButton("📆 Pianifica", callback_data=f"plan_{order_id}")
            ])
        else:
            # Per altri stati (new, shown, completed, rejected) → "Modifica contatti", "Indietro"
            buttons.append([
                InlineKeyboardButton("✏️ Modifica contatti", callback_data=f"edit_contacts_{order_id}")
            ])
        
        buttons.append([InlineKeyboardButton("⬅️ Torna alla lista", callback_data=f"back_to_list_{category}")])

        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 🔟 VISUALIZZA DETTAGLI ORDINE PIANIFICATO
    # ============================================================
    async def show_planned_order_details(self, chat_id, message_id, order, planning_date=None, planning_time=None):
        """Mostra i dettagli di un ordine pianificato con i button per interventi, feedback, indietro"""
        order_id = order.get("id", "N/D")
        desc = order.get("description", "")
        customer = order.get("customer_name", "")
        address = order.get("address", "")
        phone = order.get("phone", "")
        email = order.get("email", "")
        city = order.get("city", "")

        text = (
            f"📦 *Dettagli ordine N. {order_id}*\n\n"
            f"*Descrizione:* {desc}\n"
            f"*Luogo:* {city}\n"
            f"*Indirizzo:* {address}\n\n"
            f"👤*Cliente:* {customer}\n"
            f"☎️*Telefono:* {phone}\n"
            f"📧*Email:* {email}"
        )
        
        if planning_date and planning_time:
            text += f"\n\n📅*Data/Ora sopralluogo:* {planning_date} alle {planning_time}"

        buttons = [
            [
                InlineKeyboardButton("✅ OK", callback_data=f"mark_ok_{order_id}"),
                InlineKeyboardButton("❌ KO", callback_data=f"mark_ko_{order_id}"),
                InlineKeyboardButton("⏸️ Sospeso", callback_data=f"mark_suspended_{order_id}")
            ],
            [
                InlineKeyboardButton("➕ Aggiungi interventi", callback_data=f"add_interventions_{order_id}")
            ],
            [InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_list_planned_{order_id}")]
        ]

        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣1️⃣ DISABILITA BUTTON MESSAGGIO DETTAGLI ORDINE
    # ============================================================
    async def disable_order_details_buttons(self, chat_id, message_id, order):
        """Disabilita i button del messaggio di dettagli ordine (dopo pianificazione)"""
        order_id = order.get("id", "N/D")
        desc = order.get("description", "")
        customer = order.get("customer_name", "")
        address = order.get("address", "")
        phone = order.get("phone", "")
        email = order.get("email", "")
        city = order.get("city", "")

        text = (
            f"📦 *Dettagli ordine N. {order_id}*\n\n"
            f"*Descrizione:* {desc}\n"
            f"*Luogo:* {city}\n"
            f"*Indirizzo:* {address}\n\n"
            f"👤*Cliente:* {customer}\n"
            f"☎️*Telefono:* {phone}\n"
            f"📧*Email:* {email}\n\n"
            f"✅ *Pianificazione confermata*"
        )

        return await self.safe_edit_message(
            chat_id, message_id, text,
            None,  # Nessun button
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣2️⃣ SELEZIONE INTERVENTI
    # ============================================================
    async def show_interventions_selection(self, chat_id, message_id, order_id, selected_interventions=None):
        """Mostra la selezione degli interventi con checkbox"""
        if selected_interventions is None:
            selected_interventions = []
        
        interventions = [
            {"id": "1", "name": "Adeguamento dell'impianto elettrico esistente"},
            {"id": "2", "name": "Sostituzione o integrazione del quadro elettrico"},
            {"id": "3", "name": "Rifacimento o messa a norma delle linee elettriche"}
        ]
        
        text = f"📝 *Seleziona gli interventi eseguiti per l'ordine N. {order_id}*\n\n"
        
        buttons = []
        for intervention in interventions:
            iid = intervention["id"]
            is_selected = iid in selected_interventions
            checkbox = "✅" if is_selected else "☐"
            text += f"{checkbox} {intervention['name']}\n"
            buttons.append([
                InlineKeyboardButton(
                    f"{checkbox} {intervention['name']}",
                    callback_data=f"toggle_intervention_{iid}"
                )
            ])
        
        # Aggiungi button Conferma e Indietro
        buttons.append([
            InlineKeyboardButton("✅ Conferma interventi", callback_data="confirm_interventions")
        ])
        buttons.append([
            InlineKeyboardButton("⬅️ Indietro", callback_data="back_from_interventions")
        ])
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣3️⃣ CONFERMA INTERVENTI
    # ============================================================
    async def show_interventions_confirmation(self, chat_id, message_id):
        """Mostra il messaggio di conferma dopo aggiunta interventi"""
        text = (
            "✨ *Magnifico!*\n\n"
            "Abbiamo ricevuto il tuo feedback sul sopralluogo.\n"
            "A breve compileremo un preventivo e te lo comunicheremo al più presto!\n\n"
            "Per altri aggiornamenti puoi consultare il menù qui in basso.⬇️"
        )
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            None,  # Nessun button
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣4️⃣ STATO DI TUTTI GLI ORDINI
    # ============================================================
    async def show_all_orders_status(self, chat_id, message_id, orders):
        """Mostra lo stato di TUTTI gli ordini dell'utente come lista cliccabile"""
        text = "📊 *Stato degli ordini*\n\nSeleziona un ordine per visualizzare i dettagli:"
        
        if not orders:
            text = "📊 *Stato degli ordini*\n\nNessun ordine assegnato."
            buttons = [
                [InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")]
            ]
        else:
            # Mappa dei stati senza emoji (solo testo)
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
            
            # Crea un button per ogni ordine
            buttons = []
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
            
            # Aggiungi bottone indietro
            buttons.append([
                InlineKeyboardButton("⬅️ Indietro", callback_data="menu_back")
            ])
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣5️⃣ SELEZIONE MOTIVAZIONE KO
    # ============================================================
    async def show_ko_reason_selection(self, chat_id, message_id, order_id):
        """Mostra dropdown con motivazioni per marcare come KO"""
        text = f"📋 *Seleziona motivazione KO per ordine N. {order_id}*\n\nPerché il sopralluogo non è andato a buon fine?"
        
        reasons = [
            {"id": "ko_roof", "text": "Condizioni del tetto non idonee"},
            {"id": "ko_client", "text": "Ripensamento cliente"},
            {"id": "ko_extra", "text": "Necessità lavori aggiuntivi"},
            {"id": "ko_permits", "text": "Autorizzazioni mancanti"},
            {"id": "ko_other", "text": "Altro"}
        ]
        
        buttons = []
        for idx, reason in enumerate(reasons):
            buttons.append([
                InlineKeyboardButton(
                    reason["text"],
                    callback_data=f"select_ko_reason_{idx}_{order_id}"
                )
            ])
        
        buttons.append([
            InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_planned_{order_id}")
        ])
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣6️⃣ CAMPO NOTE KO
    # ============================================================
    async def prompt_ko_notes(self, chat_id, order_id):
        """Chiede l'inserimento di note aggiuntive per KO"""
        text = f"📝 *Note aggiuntive per ordine N. {order_id}*\n\nInserisci note o commenti (puoi anche inviare /skip per saltare):"
        
        await self.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣7️⃣ SELEZIONE MOTIVAZIONE SOSPESO
    # ============================================================
    async def show_suspended_reason_selection(self, chat_id, message_id, order_id):
        """Mostra dropdown con motivazioni per marcare come Sospeso"""
        text = f"📋 *Seleziona motivazione Sospeso per ordine N. {order_id}*\n\nPerché il sopralluogo è sospeso?"
        
        reasons = [
            {"id": "susp_landscape", "text": "Paesaggistica"},
            {"id": "susp_permits", "text": "Autorizzazioni condominiali"},
            {"id": "susp_extra", "text": "Valutazione lavori extra"},
            {"id": "susp_availability", "text": "Indisponibilità cliente"},
            {"id": "susp_refurb", "text": "Ristrutturazione in corso"},
            {"id": "susp_other", "text": "Altro"}
        ]
        
        buttons = []
        for idx, reason in enumerate(reasons):
            buttons.append([
                InlineKeyboardButton(
                    reason["text"],
                    callback_data=f"select_suspended_reason_{idx}_{order_id}"
                )
            ])
        
        buttons.append([
            InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_planned_{order_id}")
        ])
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣8️⃣ CAMPO NOTE SOSPESO
    # ============================================================
    async def prompt_suspended_notes(self, chat_id, order_id):
        """Chiede l'inserimento di note aggiuntive per Sospeso"""
        text = f"📝 *Note aggiuntive per ordine N. {order_id}*\n\nInserisci note o commenti (puoi anche inviare /skip per saltare):"
        
        await self.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="Markdown"
        )

    # ============================================================
    # 1️⃣9️⃣ CONFERMA STATO ORDINE
    # ============================================================
    async def show_status_confirmation(self, chat_id, message_id, order_id, status, reason_text):
        """Mostra conferma dopo aver selezionato uno stato"""
        status_map = {
            "ko": "❌ KO",
            "ok": "✅ OK",
            "suspended": "⏸️ Sospeso"
        }
        
        text = f"{status_map.get(status, status)}\n\n*Ordine N. {order_id}*\n\n{reason_text}\n\nMarcato come *{status_map.get(status, status)}*."
        
        buttons = [
            [InlineKeyboardButton("⬅️ Torna ai sopralluoghi", callback_data="menu_planned")]
        ]
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 2️⃣0️⃣ FEEDBACK - CAMBIA STATO ORDINE
    # ============================================================
    async def show_feedback_status_selection(self, chat_id, message_id, order_id):
        """Mostra i button per cambiare stato dell'ordine nella sezione Feedback"""
        text = f"📋 *Feedback - Ordine N. {order_id}*\n\nCosa desideri fare?"
        
        buttons = [
            [
                InlineKeyboardButton("✅ OK", callback_data=f"feedback_mark_ok_{order_id}"),
                InlineKeyboardButton("❌ KO", callback_data=f"feedback_mark_ko_{order_id}"),
                InlineKeyboardButton("⏸️ Sospeso", callback_data=f"feedback_mark_suspended_{order_id}")
            ],
            [
                InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_planned_{order_id}")
            ]
        ]
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 2️⃣0️⃣ MODIFICA CONTATTI CLIENTE
    # ============================================================
    async def show_edit_contacts_menu(self, chat_id, message_id, order):
        """Mostra il menù per modificare i contatti del cliente"""
        order_id = order.get("id", "N/D")
        customer_name = order.get("customer_name", "N/A")
        phone = order.get("phone", "N/A")
        email = order.get("email", "N/A")
        address = order.get("address", "N/A")
        city = order.get("city", "N/A")
        
        text = (
            f"📝 *Modifica contatti ordine {order_id}*\n\n"
            f"Seleziona il campo da modificare:\n\n"
            f"👤 *Nome cliente:* {customer_name}\n"
            f"☎️ *Telefono:* {phone}\n"
            f"📧 *Email:* {email}\n"
            f"🏠 *Indirizzo:* {address}\n"
            f"🏘️ *Città:* {city}"
        )
        
        buttons = [
            [InlineKeyboardButton("👤 Nome", callback_data=f"edit_contact_name_{order_id}")],
            [InlineKeyboardButton("☎️ Telefono", callback_data=f"edit_contact_phone_{order_id}")],
            [InlineKeyboardButton("📧 Email", callback_data=f"edit_contact_email_{order_id}")],
            [InlineKeyboardButton("🏠 Indirizzo", callback_data=f"edit_contact_address_{order_id}")],
            [InlineKeyboardButton("🏘️ Città", callback_data=f"edit_contact_city_{order_id}")],
            [InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_order_details_all_{order_id}")]
        ]
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 2️⃣1️⃣ RICHIESTA NUOVO VALORE PER CONTATTO
    # ============================================================
    async def prompt_for_contact_value(self, chat_id, message_id, order_id, field_label):
        """Chiede all'utente di inserire il nuovo valore per un contatto"""
        text = (
            f"📝 *Inserisci il nuovo valore per:*\n"
            f"{field_label}\n\n"
            f"_(Invia il nuovo valore come messaggio di testo)_"
        )
        
        buttons = [
            [InlineKeyboardButton("❌ Annulla", callback_data=f"back_to_edit_contacts_{order_id}")]
        ]
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 2️⃣2️⃣ MODIFICA DATA PIANIFICAZIONE
    # ============================================================
    async def show_edit_date_menu(self, chat_id, message_id, order):
        """Mostra il menù per modificare la data di pianificazione"""
        order_id = order.get("id", "N/D")
        
        text = (
            f"📅 *Modifica data pianificazione ordine {order_id}*\n\n"
            f"Seleziona la nuova data:"
        )
        
        from datetime import datetime
        today = datetime.now().date()
        
        buttons = [
            [InlineKeyboardButton("📅 Seleziona data", callback_data=f"edit_date_calendar_{order_id}_{today.year}_{today.month}")],
            [InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_order_details_all_{order_id}")]
        ]
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 2️⃣3️⃣ MODIFICA TIPO DI INTERVENTO
    # ============================================================
    async def show_edit_interventions_menu(self, chat_id, message_id, order):
        """Mostra il menù per modificare il tipo di intervento"""
        order_id = order.get("id", "N/D")
        current_interventions = order.get("interventi_aggiunti", [])
        
        interventions = [
            {"id": "1", "name": "Adeguamento dell'impianto elettrico esistente"},
            {"id": "2", "name": "Sostituzione o integrazione del quadro elettrico"},
            {"id": "3", "name": "Rifacimento o messa a norma delle linee elettriche"}
        ]
        
        text = f"🔧 *Modifica interventi per ordine {order_id}*\n\n*Seleziona gli interventi:*\n\n"
        
        buttons = []
        for intervention in interventions:
            iid = intervention["id"]
            is_selected = iid in current_interventions
            checkbox = "✅" if is_selected else "☐"
            text += f"{checkbox} {intervention['name']}\n"
            buttons.append([
                InlineKeyboardButton(
                    f"{checkbox} {intervention['name']}",
                    callback_data=f"toggle_edit_intervention_{iid}_{order_id}"
                )
            ])
        
        buttons.append([
            InlineKeyboardButton("✅ Conferma", callback_data=f"confirm_edit_interventions_{order_id}")
        ])
        buttons.append([
            InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_order_details_all_{order_id}")
        ])
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )

    # ============================================================
    # 2️⃣4️⃣ MODIFICA ESITO/STATUS
    # ============================================================
    async def show_edit_status_menu(self, chat_id, message_id, order):
        """Mostra il menù per modificare lo stato dell'ordine"""
        order_id = order.get("id", "N/D")
        current_status = order.get("status", "N/D")
        
        status_options = [
            {"id": "new", "name": "🆕 Nuovo", "emoji": "🆕"},
            {"id": "shown", "name": "⏳ In attesa", "emoji": "⏳"},
            {"id": "accepted", "name": "✅ Accettato", "emoji": "✅"},
            {"id": "planned", "name": "📅 Pianificato", "emoji": "📅"},
            {"id": "completed", "name": "✔️ Completato", "emoji": "✔️"},
            {"id": "rejected", "name": "❌ Rifiutato", "emoji": "❌"},
            {"id": "ko", "name": "❌ KO", "emoji": "❌"},
            {"id": "ok", "name": "✅ OK", "emoji": "✅"},
            {"id": "suspended", "name": "⏸️ Sospeso", "emoji": "⏸️"}
        ]
        
        text = f"📊 *Modifica esito ordine {order_id}*\n\nStato attuale: *{current_status}*\n\n*Seleziona il nuovo stato:*"
        
        buttons = []
        for status_opt in status_options:
            buttons.append([
                InlineKeyboardButton(
                    status_opt["name"],
                    callback_data=f"set_edit_status_{status_opt['id']}_{order_id}"
                )
            ])
        
        buttons.append([
            InlineKeyboardButton("⬅️ Indietro", callback_data=f"back_to_order_details_all_{order_id}")
        ])
        
        return await self.safe_edit_message(
            chat_id, message_id, text,
            InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )