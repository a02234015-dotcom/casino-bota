import asyncio
import logging
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import LabeledPrice, PreCheckoutQuery
from config import BOT_TOKEN

# Включаем логирование
logging.basicConfig(level=logging.INFO)

# Объект бота
bot = Bot(token=BOT_TOKEN)
# Диспетчер
dp = Dispatcher()

# Временное хранилище для баланса пользователей
user_balances = {}

# --- КЛАВИАТУРЫ ---

def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🎮 Все игры (15+)", callback_data="games_menu"))
    builder.row(types.InlineKeyboardButton(text="💰 Баланс", callback_data="check_balance"))
    builder.row(types.InlineKeyboardButton(text="⭐ Купить звезды", callback_data="buy_stars"))
    return builder.as_markup()

def get_games_keyboard():
    builder = InlineKeyboardBuilder()
    # Казино игры
    builder.add(types.InlineKeyboardButton(text="🎰 Слоты", callback_data="game_slots"))
    builder.add(types.InlineKeyboardButton(text="🎲 Кубик", callback_data="game_dice"))
    builder.add(types.InlineKeyboardButton(text="🎯 Дартс", callback_data="game_darts"))
    builder.add(types.InlineKeyboardButton(text="🏀 Баскетбол", callback_data="game_basket"))
    builder.add(types.InlineKeyboardButton(text="⚽ Футбол", callback_data="game_football"))
    builder.add(types.InlineKeyboardButton(text="🎳 Боулинг", callback_data="game_bowling"))
    
    # Мини-игры (текстовые/логические)
    builder.add(types.InlineKeyboardButton(text="🪙 Монетка", callback_data="game_coin"))
    builder.add(types.InlineKeyboardButton(text="🔢 Угадай число", callback_data="game_guess"))
    builder.add(types.InlineKeyboardButton(text="✊ Камень-Ножницы", callback_data="game_rsp"))
    builder.add(types.InlineKeyboardButton(text="💣 Минер", callback_data="game_mines"))
    builder.add(types.InlineKeyboardButton(text="🃏 Блэкджек", callback_data="game_bj"))
    builder.add(types.InlineKeyboardButton(text="🔮 Предсказание", callback_data="game_magic"))
    builder.add(types.InlineKeyboardButton(text="🐎 Скачки", callback_data="game_race"))
    builder.add(types.InlineKeyboardButton(text="📦 Коробка удачи", callback_data="game_box"))
    builder.add(types.InlineKeyboardButton(text="🎟 Лотерея", callback_data="game_lotto"))
    
    builder.adjust(2)
    builder.row(types.InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main"))
    return builder.as_markup()

# --- ОБРАБОТЧИКИ КОМАНД ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_balances:
        user_balances[user_id] = 100
    await message.answer(
        f"Привет! Добро пожаловать в игровой центр.\nУ тебя есть {user_balances[user_id]} звезд.\nВыбирай раздел:",
        reply_markup=get_main_keyboard()
    )

@dp.callback_query(F.data == "games_menu")
async def games_menu(callback: types.CallbackQuery):
    await callback.message.edit_text("Выберите игру (стоимость каждой игры — 10 звезд):", reply_markup=get_games_keyboard())

@dp.callback_query(F.data == "check_balance")
async def check_balance(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    balance = user_balances.get(user_id, 100)
    await callback.answer(f"Твой баланс: {balance} звезд", show_alert=True)

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    balance = user_balances.get(user_id, 100)
    await callback.message.edit_text(
        f"У тебя есть {balance} звезд.\nВыбирай раздел:",
        reply_markup=get_main_keyboard()
    )

# --- ЛОГИКА ИГР ---

async def check_and_deduct(callback: types.CallbackQuery, cost=10):
    user_id = callback.from_user.id
    if user_balances.get(user_id, 100) < cost:
        await callback.answer("Недостаточно звезд! Пополни баланс.", show_alert=True)
        return False
    user_balances[user_id] -= cost
    return True

@dp.callback_query(F.data.startswith("game_"))
async def play_game(callback: types.CallbackQuery):
    game = callback.data.split("_")[1]
    user_id = callback.from_user.id
    
    if not await check_and_deduct(callback):
        return

    # 1-6: Встроенные игры Telegram (Dice)
    dice_games = {
        "slots": "🎰", "dice": "🎲", "darts": "🎯", 
        "basket": "🏀", "football": "⚽", "bowling": "🎳"
    }
    
    if game in dice_games:
        msg = await callback.message.answer_dice(emoji=dice_games[game])
        value = msg.dice.value
        await asyncio.sleep(3)
        
        win = False
        win_amount = 0
        
        if game == "slots" and value in [1, 22, 43, 64]: win, win_amount = True, 100
        elif game == "dice" and value >= 4: win, win_amount = True, 20
        elif game == "darts" and value >= 5: win, win_amount = True, 30
        elif game == "basket" and value >= 4: win, win_amount = True, 25
        elif game == "football" and value >= 3: win, win_amount = True, 20
        elif game == "bowling" and value >= 5: win, win_amount = True, 40
        
        if win:
            user_balances[user_id] += win_amount
            await callback.message.answer(f"🎉 Победа! Вы выиграли {win_amount} звезд!")
        else:
            await callback.message.answer("Увы, в этот раз не повезло.")
            
    # 7: Монетка
    elif game == "coin":
        res = random.choice(["Орел", "Решка"])
        if res == "Орел":
            user_balances[user_id] += 20
            await callback.message.answer(f"🪙 Выпал Орел! Вы выиграли 20 звезд!")
        else:
            await callback.message.answer(f"🪙 Выпала Решка. Проигрыш.")

    # 8: Угадай число
    elif game == "guess":
        secret = random.randint(1, 3)
        await callback.message.answer(f"🔢 Я загадал число от 1 до 3... Это было {secret}!")
        if random.randint(1, 3) == secret:
            user_balances[user_id] += 30
            await callback.message.answer("🎉 Угадали! +30 звезд!")
        else:
            await callback.message.answer("Не угадали.")

    # 9: Камень-Ножницы-Бумага
    elif game == "rsp":
        bot_choice = random.choice(["✊", "✌️", "✋"])
        await callback.message.answer(f"Твой выбор принят! Мой выбор: {bot_choice}")
        if random.random() > 0.6: # 40% шанс победы
            user_balances[user_id] += 25
            await callback.message.answer("🎉 Ты победил! +25 звезд!")
        else:
            await callback.message.answer("Я победил или ничья!")

    # 10: Минер
    elif game == "mines":
        if random.random() > 0.5:
            user_balances[user_id] += 40
            await callback.message.answer("💣 Ты прошел по минному полю! +40 звезд!")
        else:
            await callback.message.answer("💣 БАБАХ! Ты подорвался.")

    # 11: Блэкджек (упрощенный)
    elif game == "bj":
        score = random.randint(15, 21)
        bot_score = random.randint(15, 21)
        await callback.message.answer(f"Твои очки: {score}, мои очки: {bot_score}")
        if score > bot_score:
            user_balances[user_id] += 30
            await callback.message.answer("🃏 Ты выиграл! +30 звезд!")
        else:
            await callback.message.answer("🃏 Я выиграл!")

    # 12: Магический шар
    elif game == "magic":
        res = random.choice(["Да", "Нет", "Возможно", "Определенно да", "Ни за что"])
        await callback.message.answer(f"🔮 Шар говорит: {res}")
        if "да" in res.lower():
            user_balances[user_id] += 15
            await callback.message.answer("Шар принес удачу! +15 звезд!")

    # 13: Скачки
    elif game == "race":
        horse = random.randint(1, 4)
        await callback.message.answer(f"🐎 Твоя лошадь пришла {horse}-й!")
        if horse == 1:
            user_balances[user_id] += 50
            await callback.message.answer("🏆 Твоя лошадь первая! +50 звезд!")

    # 14: Коробка удачи
    elif game == "box":
        prize = random.choice([0, 5, 10, 20, 50, 100])
        user_balances[user_id] += prize
        await callback.message.answer(f"📦 В коробке было {prize} звезд!")

    # 15: Лотерея
    elif game == "lotto":
        ticket = random.randint(100, 999)
        win_ticket = random.randint(100, 999)
        await callback.message.answer(f"🎟 Твой билет: {ticket}, выигрышный: {win_ticket}")
        if ticket == win_ticket:
            user_balances[user_id] += 1000
            await callback.message.answer("😱 О БОЖЕ! ТЫ ВЫИГРАЛ ДЖЕКПОТ 1000 ЗВЕЗД!")
        else:
            await callback.message.answer("Билет не выиграл.")

    await callback.message.answer(f"Твой баланс: {user_balances[user_id]} звезд.", reply_markup=get_main_keyboard())

# --- СЕКЦИЯ ПОКУПКИ ЗВЕЗД (ОБНОВЛЕННЫЕ ЦЕНЫ) ---

@dp.callback_query(F.data == "buy_stars")
async def buy_stars_menu(callback: types.CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="⭐ 50 звезд за 5 XTR", callback_data="buy_50"))
    builder.row(types.InlineKeyboardButton(text="⭐ 200 звезд за 20 XTR", callback_data="buy_200"))
    builder.row(types.InlineKeyboardButton(text="⭐ 500 звезд за 50 XTR", callback_data="buy_500"))
    builder.row(types.InlineKeyboardButton(text="⭐ 1000 звезд за 100 XTR", callback_data="buy_1000"))
    builder.row(types.InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main"))
    await callback.message.edit_text("Выберите пакет звезд для покупки:", reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("buy_"))
async def send_invoice(callback: types.CallbackQuery):
    amount_type = callback.data.split("_")[1]
    
    # Новые цены по запросу пользователя
    prices_map = {
        "50": {"stars": 50, "xtr": 5},
        "200": {"stars": 200, "xtr": 20},
        "500": {"stars": 500, "xtr": 50},
        "1000": {"stars": 1000, "xtr": 100}
    }
    
    config = prices_map.get(amount_type)
    title = f"{config['stars']} Игровых Звезд"
    description = f"Пополнение баланса на {config['stars']} звезд"
    payload = f"stars_{config['stars']}"
    price = config['xtr']

    prices = [LabeledPrice(label=title, amount=price)]
    
    await bot.send_invoice(
        chat_id=callback.message.chat.id,
        title=title,
        description=description,
        payload=payload,
        provider_token="",
        currency="XTR",
        prices=prices
    )
    await callback.answer()

@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: types.Message):
    payload = message.successful_payment.invoice_payload
    user_id = message.from_user.id
    
    added_stars = int(payload.split("_")[1])
    user_balances[user_id] = user_balances.get(user_id, 100) + added_stars
    
    await message.answer(
        f"Оплата прошла успешно! Начислено {added_stars} звезд. "
        f"Баланс: {user_balances[user_id]} звезд.",
        reply_markup=get_main_keyboard()
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
