import asyncio
import logging
import random
import string
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.storage.memory import MemoryStorage
import aiohttp
import json

# ============================================
# 🔥 ВСТАВЬ СВОИ ТОКЕНЫ СЮДА
# ============================================
BOT_TOKEN = "8863032913:AAEAFP1mDyig2xUNFb8zZfxMBBi4trwY0nw"  # Токен от @BotFather
CRYPTO_TOKEN = "628859:AAKwJXNGG7vfshu6HhNW186Z5we2FtA4tdB"      # Токен от @CryptoBot (Crypto Pay)
SHOP_ID = "628859"                                   # ID магазина от @CryptoBot
DEVELOPER_ID = 8216255332                               # Твой Telegram ID (узнать у @userinfobot)
# ============================================

# Цена для всех продуктов (10 USDT)
PRICE_USDT = 10

# Текст товаров-заглушек
PRODUCTS = {
    "stiller": {
        "name": "Стиллер",
        "text": """
✅ ВЫ ПРИОБРЕЛИ СТИЛЛЕР!

📥 Ссылка: https://example.com/stiller
🔑 Ключ: STILLER-KEY-XXXX-YYYY
📖 Инструкция: https://example.com/guide
"""
    },
    "otc": {
        "name": "OTC BOT",
        "text": """
✅ ВЫ ПРИОБРЕЛИ OTC BOT!

📥 Ссылка: https://example.com/otc
🔑 Ключ: OTC-KEY-XXXX-YYYY
📖 Инструкция: https://example.com/guide
"""
    },
    "tdata": {
        "name": "T DATA",
        "text": """
✅ ВЫ ПРИОБРЕЛИ T DATA!

📥 Ссылка: https://example.com/tdata
🔑 Ключ: TDATA-KEY-XXXX-YYYY
📖 Инструкция: https://example.com/guide
"""
    }
}

# ============ ИНИЦИАЛИЗАЦИЯ ============
logging.basicConfig(level=logging.INFO)
storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=storage)

# База данных в памяти
users_db = {}

# ============ КЛАВИАТУРЫ ============

def main_menu():
    buttons = [
        [InlineKeyboardButton(text="🛒 Покупка софта", callback_data="buy_soft")],
        [InlineKeyboardButton(text="👥 Реферальная программа", callback_data="referral")],
        [InlineKeyboardButton(text="📩 Написать разработчику", callback_data="contact_dev")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def choose_product():
    buttons = [
        [InlineKeyboardButton(text="💀 Стиллер - 10 USDT", callback_data="product_stiller")],
        [InlineKeyboardButton(text="🤖 OTC BOT - 10 USDT", callback_data="product_otc")],
        [InlineKeyboardButton(text="📊 T DATA - 10 USDT", callback_data="product_tdata")],
        [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def payment_keyboard(invoice_url):
    buttons = [
        [InlineKeyboardButton(text="💳 Перейти к оплате", url=invoice_url)],
        [InlineKeyboardButton(text="✅ Проверить оплату", callback_data="check_payment")],
        [InlineKeyboardButton(text="🔙 Отмена", callback_data="back_to_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def back_to_menu_button():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
    ])

# ============ РАБОТА С CRYPTO BOT ============

async def create_invoice(amount, user_id, product_name):
    """Создает счет в Crypto Bot"""
    url = "https://api.cryptobot.ai/v1/invoice/create"
    headers = {
        "Content-Type": "application/json",
        "Crypto-Pay-API-Token": CRYPTO_TOKEN
    }
    payload = {
        "shop_id": SHOP_ID,
        "amount": str(amount),
        "currency_type": "crypto",
        "asset": "USDT",
        "description": f"{product_name} для пользователя {user_id}",
        "expiration_time": 600
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload) as response:
            if response.status == 200:
                data = await response.json()
                if data.get('ok'):
                    return data['result']
                else:
                    logging.error(f"Ошибка: {data}")
                    return None
            else:
                logging.error(f"HTTP ошибка: {response.status}")
                return None

async def check_invoice_status(invoice_id):
    """Проверяет статус счета"""
    url = "https://api.cryptobot.ai/v1/invoice/status"
    headers = {
        "Content-Type": "application/json",
        "Crypto-Pay-API-Token": CRYPTO_TOKEN
    }
    payload = {"invoice_id": invoice_id}

    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload) as response:
            if response.status == 200:
                data = await response.json()
                if data.get('ok'):
                    return data['result']
                else:
                    return None
            else:
                return None

# ============ РЕФЕРАЛКА ============

def generate_ref_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

# ============ ХЭНДЛЕРЫ ============

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    
    if user_id not in users_db:
        users_db[user_id] = {
            "is_paid": False,
            "invoice_id": None,
            "product": None,
            "ref_code": generate_ref_code(),
            "referrer_id": None,
            "ref_count": 0,
            "ref_earnings": 0
        }
    
    # Проверка реферальной ссылки
    args = message.text.split()
    if len(args) > 1:
        ref_code = args[1].replace("ref_", "")
        for uid, data in users_db.items():
            if data.get("ref_code") == ref_code and uid != user_id:
                if not users_db[user_id].get("referrer_id"):
                    users_db[user_id]["referrer_id"] = uid
                    users_db[uid]["ref_count"] += 1
                    users_db[uid]["ref_earnings"] += 5
                    await bot.send_message(
                        uid,
                        f"🎉 Новый реферал! {message.from_user.first_name}\n"
                        f"👥 Всего: {users_db[uid]['ref_count']}\n"
                        f"💰 Заработано: {users_db[uid]['ref_earnings']} USDT",
                        reply_markup=back_to_menu_button()
                    )
                break
    
    # Если уже купил
    if users_db[user_id].get("is_paid", False):
        product_key = users_db[user_id].get("product", "stiller")
        product_text = PRODUCTS.get(product_key, {}).get("text", PRODUCTS["stiller"]["text"])
        await message.answer(
            f"🔑 Вы уже купили софт!\n\n{product_text}",
            reply_markup=main_menu()
        )
        return
    
    await message.answer(
        f"👋 Привет, {message.from_user.first_name}!\n\n"
        f"🤖 Я бот для продажи софта.\n"
        f"Выбери действие:",
        reply_markup=main_menu()
    )

@dp.callback_query(F.data == "contact_dev")
async def contact_developer(callback: CallbackQuery):
    await callback.message.edit_text(
        "📩 **Связь с разработчиком**\n\n"
        "По всем вопросам:\n"
        f"👤 Написать: @{bot.username}\n\n"
        "💡 Отвечаю в течение 24 часов.",
        reply_markup=back_to_menu_button()
    )
    await callback.answer()

@dp.callback_query(F.data == "referral")
async def referral_program(callback: CallbackQuery):
    user_id = callback.from_user.id
    user_data = users_db.get(user_id, {})
    
    ref_code = user_data.get("ref_code", generate_ref_code())
    if not users_db[user_id].get("ref_code"):
        users_db[user_id]["ref_code"] = ref_code
    
    ref_link = f"https://t.me/{bot.username}?start=ref_{ref_code}"
    ref_count = user_data.get("ref_count", 0)
    ref_earnings = user_data.get("ref_earnings", 0)
    
    await callback.message.edit_text(
        f"👥 **Реферальная программа**\n\n"
        f"💰 За каждого друга - **5 USDT**!\n\n"
        f"📊 **Статистика:**\n"
        f"👤 Приглашено: {ref_count}\n"
        f"💵 Заработано: {ref_earnings} USDT\n\n"
        f"🔗 **Твоя ссылка:**\n"
        f"`{ref_link}`",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Копировать ссылку", callback_data="copy_ref_link")],
            [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
        ])
    )
    await callback.answer()

@dp.callback_query(F.data == "copy_ref_link")
async def copy_referral_link(callback: CallbackQuery):
    user_id = callback.from_user.id
    ref_code = users_db.get(user_id, {}).get("ref_code", generate_ref_code())
    ref_link = f"https://t.me/{bot.username}?start=ref_{ref_code}"
    
    await callback.answer(f"Ссылка скопирована!", show_alert=True)
    await callback.message.answer(
        f"🔗 Ссылка:\n`{ref_link}`",
        reply_markup=back_to_menu_button()
    )

@dp.callback_query(F.data == "buy_soft")
async def buy_soft(callback: CallbackQuery):
    user_id = callback.from_user.id
    
    if users_db[user_id].get("is_paid", False):
        product_key = users_db[user_id].get("product", "stiller")
        product_text = PRODUCTS.get(product_key, {}).get("text", PRODUCTS["stiller"]["text"])
        await callback.answer("Вы уже купили!", show_alert=True)
        await callback.message.edit_text(
            f"🔑 Вы уже купили!\n\n{product_text}",
            reply_markup=main_menu()
        )
        return
    
    await callback.message.edit_text(
        "🛒 **Выбери софт:**\n\n"
        "Все по **10 USDT**",
        reply_markup=choose_product()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("product_"))
async def select_product(callback: CallbackQuery):
    user_id = callback.from_user.id
    product_key = callback.data.replace("product_", "")
    
    if users_db[user_id].get("is_paid", False):
        await callback.answer("Вы уже купили!", show_alert=True)
        return
    
    users_db[user_id]["product"] = product_key
    product_name = PRODUCTS.get(product_key, {}).get("name", "Софт")
    
    invoice = await create_invoice(PRICE_USDT, user_id, product_name)
    if not invoice:
        await callback.message.edit_text(
            "❌ Ошибка создания счета",
            reply_markup=back_to_menu_button()
        )
        await callback.answer()
        return
    
    invoice_id = invoice['invoice_id']
    bot_url = invoice['bot_url']
    users_db[user_id]["invoice_id"] = invoice_id
    
    await callback.message.edit_text(
        f"💸 **Оплата {product_name}**\n\n"
        f"💵 Сумма: {PRICE_USDT} USDT\n"
        f"🆔 Счет: {invoice_id}\n\n"
        f"⏳ Действует 10 минут",
        reply_markup=payment_keyboard(bot_url)
    )
    await callback.answer()

@dp.callback_query(F.data == "check_payment")
async def check_payment(callback: CallbackQuery):
    user_id = callback.from_user.id
    
    if user_id not in users_db:
        await callback.answer("Ошибка! /start", show_alert=True)
        return
    
    if users_db[user_id].get("is_paid", False):
        product_key = users_db[user_id].get("product", "stiller")
        product_text = PRODUCTS.get(product_key, {}).get("text", PRODUCTS["stiller"]["text"])
        await callback.answer("Уже оплачено!", show_alert=True)
        await callback.message.edit_text(
            f"🔑 Ваш доступ:\n\n{product_text}",
            reply_markup=main_menu()
        )
        return
    
    invoice_id = users_db[user_id].get("invoice_id")
    if not invoice_id:
        await callback.answer("Счет не найден", show_alert=True)
        return
    
    status_data = await check_invoice_status(invoice_id)
    if not status_data:
        await callback.answer("Ошибка проверки", show_alert=True)
        return
    
    status = status_data.get('status')
    
    if status == "paid":
        product_key = users_db[user_id].get("product", "stiller")
        product_name = PRODUCTS.get(product_key, {}).get("name", "софт")
        product_text = PRODUCTS.get(product_key, {}).get("text", PRODUCTS["stiller"]["text"])
        
        users_db[user_id]["is_paid"] = True
        
        await callback.answer("✅ ОПЛАТА ПОДТВЕРЖДЕНА!", show_alert=True)
        await callback.message.edit_text(
            f"🎉 Поздравляем!\n\n{product_text}",
            reply_markup=main_menu()
        )
        
        # Уведомление разработчику
        await bot.send_message(
            DEVELOPER_ID,
            f"💰 НОВАЯ ПРОДАЖА!\n"
            f"👤 {callback.from_user.full_name} (@{callback.from_user.username})\n"
            f"📦 {product_name}\n"
            f"💵 {PRICE_USDT} USDT"
        )
        
    elif status == "expired":
        await callback.answer("⏳ Счет просрочен", show_alert=True)
        users_db[user_id]["invoice_id"] = None
        await callback.message.edit_text(
            "⏳ Счет просрочен. Начните заново.",
            reply_markup=main_menu()
        )
    else:
        await callback.answer("⏳ Еще не оплачено", show_alert=True)

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    
    if users_db[user_id].get("is_paid", False):
        product_key = users_db[user_id].get("product", "stiller")
        product_text = PRODUCTS.get(product_key, {}).get("text", PRODUCTS["stiller"]["text"])
        await callback.message.edit_text(
            f"🔑 Ваш доступ:\n\n{product_text}",
            reply_markup=main_menu()
        )
        return
    
    await callback.message.edit_text(
        "🏠 **Главное меню**",
        reply_markup=main_menu()
    )
    await callback.answer()

# ============ ЗАПУСК ============
async def main():
    print("🚀 Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
