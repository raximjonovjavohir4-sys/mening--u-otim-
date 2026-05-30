import os
import asyncio
import logging
import edge_tts
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

logging.basicConfig(level=logging.INFO)

# Telegram Bot Token
BOT_TOKEN = "8822355886:AAF9tNC5ZPCThUHBAeRJ4aGPBjxEF8Lw1uQ"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class BotStates(StatesGroup):
    choosing_voice = State()
    waiting_for_text = State()

def get_main_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.button(text="Text to audio 🎙️")
    return builder.as_markup(resize_keyboard=True)

def get_voices_inline():
    builder = InlineKeyboardBuilder()
    builder.button(text="Madina 🙋🏻‍♀️", callback_data="voice_madina")
    builder.button(text="Sardor 🙋🏻", callback_data="voice_sardor")
    builder.adjust(2)
    return builder.as_markup()

@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"👋 Assalomu alaykum, {message.from_user.full_name}!\n\nMen matnlarni o'zbekcha tabiiy ovozga o'girib beruvchi tezkor botman. 👇",
        reply_markup=get_main_keyboard()
    )

@dp.message(F.text == "Text to audio 🎙️")
async def menu_voice(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.choosing_voice)
    await message.answer("🎧 **O'zbekcha ovozlardan birini tanlang:**", reply_markup=get_voices_inline())

@dp.callback_query(BotStates.choosing_voice, F.data.startswith("voice_"))
async def voice_callback(callback: types.CallbackQuery, state: FSMContext):
    voice_type = callback.data.split("_")[1]
    await state.update_data(chosen_voice=voice_type)
    await state.set_state(BotStates.waiting_for_text)
    
    names = {"madina": "Madina 🙋🏻‍♀️", "sardor": "Sardor 🙋🏻"}
    await callback.message.edit_text(f"✅ Tanlandi: **{names[voice_type]}**\n\n📝 Endi menga ixtiyoriy o'zbekcha matn yuboring:")
    await callback.answer()

@dp.message(BotStates.waiting_for_text, F.text)
async def process_text_to_voice(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    selected_voice = user_data.get("chosen_voice", "madina")
    waiting_msg = await message.answer("⚡ *Ovoz yozilmoqda...*", parse_mode="Markdown")
    await run_tts_generation(message, message.text, selected_voice)
    await waiting_msg.delete()
    await state.clear()

async def run_tts_generation(message: types.Message, text_content: str, voice_type: str):
    file_path = f"voice_{message.from_user.id}_{message.message_id}.mp3"
    try:
        voice_id = "uz-UZ-MadinaNeural" if voice_type == "madina" else "uz-UZ-SardorNeural"
        communicate = edge_tts.Communicate(text=text_content, voice=voice_id)
        await communicate.save(file_path)
        if os.path.exists(file_path):
            audio_input = types.FSInputFile(file_path)
            await message.answer_voice(voice=audio_input, caption="Tayyor! 🎧", reply_markup=get_main_keyboard())
    except Exception as e:
        await message.answer(f"❌ Xatolik: {e}")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())