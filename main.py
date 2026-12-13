import asyncio

from aiogram import Bot, Dispatcher

from basa import sinamo_db
from dastzer import router

from bottoken import TOKEN

async def main():
    sinamo_db()

    bot = Bot(token=TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    print("bot started...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())