from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from ui.ui_manager import UIManager
from services.n8n_client_mock import (
    get_next_random_order_for_user, 
    add_user_if_not_exists, 
    update_order_status,
    get_pending_orders,
    get_accepted_orders,
    get_planned_orders,
    get_completed_orders,
    get_order_by_id,
    load_mock_data,
    save_mock_data
)
from services.state_manager import get_user_state, update_user_state, clear_user_state


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler per /start - mostra messaggio di benvenuto"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    ui: UIManager = context.bot_data["ui"]
    user_first_name = update.effective_user.first_name
    
    # Auto-registra l'utente
    add_user_if_not_exists(user_id)

    welcome_text = (
        f"👋 *Benvenuto, {user_first_name}!*\n\n"
        "Sono il bot di gestione ordini di UniEnergy. 🚀\n\n"
        "Qui puoi:\n"
        "✔️ Accettare o rifiutare ordini\n"
        "📅 Pianificare sopralluoghi\n"
        "📋 Gestire i tuoi incarichi\n\n"
        "Usa il menu qui sotto per navigare, oppure:\n"
        "• `/testordine` - Visualizza un ordine di prova"
    )

    await context.bot.send_message(
        chat_id=chat_id,
        text=welcome_text,
        parse_mode="Markdown",
        reply_markup=ui.permanent_menu
    )


async def testordine_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler per /testordine - mostra un ordine casuale non ancora mostrato"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    ui: UIManager = context.bot_data["ui"]

    order = get_next_random_order_for_user(user_id)
    if not order:
        await context.bot.send_message(
            chat_id=chat_id,
            text="Nessun ordine disponibile al momento.",
            reply_markup=ui.permanent_menu
        )
        return

    # Marca l'ordine come "shown" solo se è ancora "new" (non ancora marcato)
    if order.get('status') == 'new':
        update_order_status(order['id'], "shown")
    
    await ui.send_new_order_message(chat_id, order)

async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler per messaggi di testo - gestisce il button Menù e le note per KO/Sospeso"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    ui: UIManager = context.bot_data["ui"]
    text = update.message.text

    if text == "📋 Menù":
        # Mostra il menu principale
        await ui.show_main_menu(chat_id)
        return
    
    # Gestisci le note per KO
    state = get_user_state(user_id)
    
    if "ko_order" in state:
        order_id = state.get("ko_order")
        order = get_order_by_id(order_id)
        
        if not order:
            await update.message.reply_text("Ordine non trovato.")
            return
        
        ko_reason = state.get("ko_reason", "")
        ko_message_id = state.get("ko_message_id")
        ko_notes = text if text != "/skip" else ""
        
        # Aggiorna l'ordine con status KO e salva note
        update_order_status(order_id, "ko")
        
        # Salva le note nel JSON
        data = load_mock_data()
        if order_id in data.get("orders", {}):
            data["orders"][order_id]["ko_reason"] = ko_reason
            data["orders"][order_id]["ko_notes"] = ko_notes
            save_mock_data(data)
        
        # Mostra conferma
        confirmation_text = f"Motivazione: {ko_reason}\n"
        if ko_notes:
            confirmation_text += f"Note: {ko_notes}"
        
        await ui.show_status_confirmation(
            chat_id=chat_id,
            message_id=ko_message_id,
            order_id=order_id,
            status="ko",
            reason_text=confirmation_text
        )
        
        clear_user_state(user_id)
        return
    
    # Gestisci le note per Sospeso
    if "suspended_order" in state:
        order_id = state.get("suspended_order")
        order = get_order_by_id(order_id)
        
        if not order:
            await update.message.reply_text("Ordine non trovato.")
            return
        
        suspended_reason = state.get("suspended_reason", "")
        suspended_message_id = state.get("suspended_message_id")
        suspended_notes = text if text != "/skip" else ""
        
        # Aggiorna l'ordine con status Sospeso e salva note
        update_order_status(order_id, "suspended")
        
        # Salva le note nel JSON
        data = load_mock_data()
        if order_id in data.get("orders", {}):
            data["orders"][order_id]["suspended_reason"] = suspended_reason
            data["orders"][order_id]["suspended_notes"] = suspended_notes
            save_mock_data(data)
        
        # Mostra conferma
        confirmation_text = f"Motivazione: {suspended_reason}\n"
        if suspended_notes:
            confirmation_text += f"Note: {suspended_notes}"
        
        await ui.show_status_confirmation(
            chat_id=chat_id,
            message_id=suspended_message_id,
            order_id=order_id,
            status="suspended",
            reason_text=confirmation_text
        )
        
        clear_user_state(user_id)
        return
    
    # ===================================================================
    # MODIFICA CONTATTI - Cattura il nuovo valore
    # ===================================================================
    editing_field = state.get("editing_field")
    if editing_field:
        # L'utente sta editando un campo contatto
        new_value = update.message.text.strip()
        editing_order_id = state.get("editing_order")
        editing_message_id = state.get("editing_message_id")
        
        order = get_order_by_id(editing_order_id)
        if not order:
            await update.message.reply_text("❌ Ordine non trovato.")
            clear_user_state(user_id)
            return
        
        # Aggiorna il campo dell'ordine
        field_mapping = {
            "name": "customer_name",
            "phone": "phone",
            "email": "email",
            "address": "address",
            "city": "city"
        }
        
        order_field = field_mapping.get(editing_field)
        if order_field:
            order[order_field] = new_value
            
            # Salva l'ordine aggiornato
            from services.n8n_client_mock import save_orders
            save_orders(user_id, [order])
            
            # Torna al menù di modifica contatti
            ui: UIManager = context.bot_data["ui"]
            try:
                await ui.safe_edit_message(
                    chat_id=update.message.chat_id,
                    message_id=editing_message_id,
                    text=(
                        f"✅ *{field_mapping.get(editing_field, 'Campo')} aggiornato!*\n\n"
                        f"Nuovo valore: {new_value}"
                    ),
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⬅️ Torna ai contatti", callback_data=f"back_to_edit_contacts_{editing_order_id}")]
                    ]),
                    parse_mode="Markdown"
                )
            except:
                pass
        
        # Ripulisci lo stato
        clear_user_state(user_id)
        return
    
    # Default: messaggio generico
    await update.message.reply_text(
        "Usa il button 📋 Menù per navigare! 📦"
    )

