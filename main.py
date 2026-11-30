
import os
import sqlite3
from datetime import date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters, ConversationHandler
)

TOKEN = os.getenv("BOT_TOKEN")
DB = "hisob.db"

SALE, EXPENSE, DEBT = range(3)


def db():
    return sqlite3.connect(DB)


def setup_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store TEXT, item TEXT, cost REAL, price REAL,
        payment TEXT, created TEXT
    );
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store TEXT, category TEXT, amount REAL,
        note TEXT, created TEXT
    );
    CREATE TABLE IF NOT EXISTS debts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store TEXT, person TEXT, amount REAL,
        kind TEXT, note TEXT, created TEXT
    );
    """)
    con.commit()
    con.close()


def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 Savdo kiritish", callback_data="sale"),
         InlineKeyboardButton("💸 Xarajat", callback_data="expense")],
        [InlineKeyboardButton("📒 Qarz", callback_data="debt"),
         InlineKeyboardButton("📊 Hisobot", callback_data="report")],
        [InlineKeyboardButton("🏪 Do‘konni almashtirish", callback_data="store")]
    ])


def stores():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Nodirbek Mobile", callback_data="store:Nodirbek Mobile")],
        [InlineKeyboardButton("Mobil Plus", callback_data="store:Mobil Plus")]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Assalomu alaykum! 📊 Buxgalteriya botiga xush kelibsiz.\n"
        "Avval do‘konni tanlang:",
        reply_markup=stores()
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data

    if data == "store":
        await q.edit_message_text("Do‘konni tanlang:", reply_markup=stores())
        return

    if data.startswith("store:"):
        context.user_data["store"] = data.split(":", 1)[1]
        await q.edit_message_text(
            f"🏪 Do‘kon: {context.user_data['store']}\n"
            "Menyu:",
            reply_markup=menu()
        )
        return

    if not context.user_data.get("store"):
        await q.edit_message_text("Avval do‘konni tanlang:", reply_markup=stores())
        return

    if data == "sale":
        await q.edit_message_text(
            "Savdoni quyidagi formatda yuboring:\n\n"
            "Tovar | Kelgan narxi | Sotilgan narxi | To‘lov\n\n"
            "Misol:\n"
            "iPhone 13 | 4000000 | 4500000 | naqd"
        )
        return SALE

    if data == "expense":
        await q.edit_message_text(
            "Xarajatni formatda yuboring:\n"
            "Kategoriya | Summa | Izoh\n\n"
            "Misol:\n"
            "Ijara | 1500000 | Dekabr oyi"
        )
        return EXPENSE

    if data == "debt":
        await q.edit_message_text(
            "Qarzni formatda yuboring:\n"
            "Ism | Summa | turi | izoh\n\n"
            "Turi: oldim yoki berdim\n"
            "Misol: Ali | 500000 | oldim | Telefon uchun"
        )
        return DEBT

    if data == "report":
        await report(update, context)
        return


async def sale_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        parts = [x.strip() for x in update.message.text.split("|")]
        if len(parts) < 4:
            raise ValueError()
        item, cost, price, payment = parts[:4]
        cost, price = float(cost), float(price)
        store = context.user_data["store"]

        con = db()
        con.execute(
            "INSERT INTO sales(store,item,cost,price,payment,created) VALUES(?,?,?,?,?,?)",
            (store, item, cost, price, payment, date.today().isoformat())
        )
        con.commit()
        con.close()

        await update.message.reply_text(
            f"✅ Savdo saqlandi!\n"
            f"🏪 {store}\n📱 {item}\n"
            f"💵 Sotuv: {price:,.0f} so‘m\n"
            f"📈 Yalpi foyda: {price-cost:,.0f} so‘m",
            reply_markup=menu()
        )
    except Exception:
        await update.message.reply_text(
            "Format xato. Masalan:\n"
            "iPhone 13 | 4000000 | 4500000 | naqd",
            reply_markup=menu()
        )
    return ConversationHandler.END


async def expense_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        parts = [x.strip() for x in update.message.text.split("|")]
        category, amount, note = parts[0], float(parts[1]), parts[2]
        con = db()
        con.execute(
            "INSERT INTO expenses(store,category,amount,note,created) VALUES(?,?,?,?,?)",
            (context.user_data["store"], category, amount, note, date.today().isoformat())
        )
        con.commit()
        con.close()
        await update.message.reply_text(
            f"✅ Xarajat saqlandi: {amount:,.0f} so‘m",
            reply_markup=menu()
        )
    except Exception:
        await update.message.reply_text(
            "Format xato.\nMasalan: Ijara | 1500000 | Dekabr",
            reply_markup=menu()
        )
    return ConversationHandler.END


async def debt_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        parts = [x.strip() for x in update.message.text.split("|")]
        person, amount, kind = parts[0], float(parts[1]), parts[2].lower()
        note = parts[3] if len(parts) > 3 else ""
        if kind not in ("oldim", "berdim"):
            raise ValueError()

        con = db()
        con.execute(
            "INSERT INTO debts(store,person,amount,kind,note,created) VALUES(?,?,?,?,?,?)",
            (context.user_data["store"], person, amount, kind, note, date.today().isoformat())
        )
        con.commit()
        con.close()
        await update.message.reply_text(
            f"✅ Qarz saqlandi: {person} — {amount:,.0f} so‘m ({kind})",
            reply_markup=menu()
        )
    except Exception:
        await update.message.reply_text(
            "Format xato.\nAli | 500000 | oldim | Telefon uchun",
            reply_markup=menu()
        )
    return ConversationHandler.END


async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    store = context.user_data.get("store", "Nodirbek Mobile")
    today = date.today().isoformat()
    con = db()

    sales = con.execute(
        "SELECT COALESCE(SUM(price),0), COALESCE(SUM(price-cost),0) "
        "FROM sales WHERE store=? AND created=?",
        (store, today)
    ).fetchone()

    expenses = con.execute(
        "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE store=? AND created=?",
        (store, today)
    ).fetchone()[0]

    debt_in = con.execute(
        "SELECT COALESCE(SUM(amount),0) FROM debts "
        "WHERE store=? AND kind='oldim'",
        (store,)
    ).fetchone()[0]

    debt_out = con.execute(
        "SELECT COALESCE(SUM(amount),0) FROM debts "
        "WHERE store=? AND kind='berdim'",
        (store,)
    ).fetchone()[0]

    con.close()

    text = (
        f"📊 {store}\n📅 {today}\n\n"
        f"💰 Bugungi savdo: {sales[0]:,.0f} so‘m\n"
        f"📈 Yalpi foyda: {sales[1]:,.0f} so‘m\n"
        f"💸 Xarajatlar: {expenses:,.0f} so‘m\n"
        f"🟢 Xarajatlardan keyingi foyda: {sales[1]-expenses:,.0f} so‘m\n\n"
        f"📒 Qarz oldim: {debt_in:,.0f} so‘m\n"
        f"📕 Qarz berdim: {debt_out:,.0f} so‘m"
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=menu())
    else:
        await update.message.reply_text(text, reply_markup=menu())


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Bekor qilindi.", reply_markup=menu())
    return ConversationHandler.END


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable kiritilmagan")

    setup_db()
    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(buttons)],
        states={
            SALE: [MessageHandler(filters.TEXT & ~filters.COMMAND, sale_message)],
            EXPENSE: [MessageHandler(filters.TEXT & ~filters.COMMAND, expense_message)],
            DEBT: [MessageHandler(filters.TEXT & ~filters.COMMAND, debt_message)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("report", report))
    app.add_handler(conv)
    app.run_polling()


if __name__ == "__main__":
    main()
