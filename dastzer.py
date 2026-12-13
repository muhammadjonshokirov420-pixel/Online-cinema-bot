from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from bottoken import ADMIN_IDS, CHANNEL_ID, CHANNEL_LINK
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from basa import (
    add_movie_db, clear_movie_id, find_movie_db, update_movie_db,
    count_movies, get_movies_page,
    add_episode_db, count_episodes, get_episode_db,
    update_episode_db, delete_episode_db,)
from qadam import AddMovie, ClearMovie, FindMovie, EditMovie
import time
router = Router()

def is_admin(message: Message) -> bool:
    return bool(message.from_user and message.from_user.id in ADMIN_IDS)

admin_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text= "🔎Ҷустуҷӯ бо ID"),KeyboardButton(text= "📥Дохилкуни")],
        [KeyboardButton(text= "📋Руйхат"),KeyboardButton(text= "🧹Тозакуни")],
        [KeyboardButton(text= "ℹ️Ёрдам"),KeyboardButton(text= "📝Ивазкуни")],
        [KeyboardButton(text= "🛑Боздоштан")]
    ],
    resize_keyboard=True
)

user_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🔎Ҷустуҷӯ бо ID"), KeyboardButton(text="📋Руйхат")],
        [KeyboardButton(text="🛑Боздоштан"), KeyboardButton(text="ℹ️Ёрдам")]
    ],
    resize_keyboard=True
)

def get_keyboard(user_id: int):
    return admin_keyboard if user_id in ADMIN_IDS else user_keyboard
    
@router.message(Command("start"))
async def start_bot(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id if message.from_user else 0
    await message.answer(text='Салом! Хуш омадед ба онлайн-кинотеатри мо. Аз тугмаҳои зерин якеро интихоб намоед:', reply_markup = get_keyboard(user_id))

@router.message(F.text == '🛑Боздоштан')
async def cansel_and_restart(message: Message, state: FSMContext):
    user_id = message.from_user.id if message.from_user else 0
    await state.clear()
    await message.answer(text="Амалиёт боздошта шуд. ", reply_markup = get_keyboard(user_id))

@router.message(F.text == '📋Руйхат')
async def show_list(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(make_text(0), reply_markup=make_kb(0)) 

per_page = 25  

def get_total_pages():
    return max(1, (count_movies() + per_page - 1) // per_page)

def make_text(page: int):
    rows = get_movies_page(page, per_page)
    text = f"Сахифа {page + 1} аз {get_total_pages()}\n\n"
    for movie_id, title, kind in rows:
        text += f"{movie_id}. {title or 'Бе ном'}\n"
    return text

def make_kb(page: int):
    b = InlineKeyboardBuilder()
    b.button(text="⬅️", callback_data=f"page_{page-1}")
    b.button(text="➡️", callback_data=f"page_{page+1}")
    b.adjust(2)
    return b.as_markup()

@router.callback_query(F.data.startswith("page_"))
async def change_page(callback: CallbackQuery):
    if not callback.data or not isinstance(callback.message, Message):
        return
    page = int(callback.data.split("_")[1])
    if page < 0 or page >= get_total_pages():
        await callback.answer("Дигар саҳифа нест")
        return

    await callback.message.edit_text(make_text(page), reply_markup=make_kb(page))
    await callback.answer()

@router.message(F.text == 'ℹ️Ёрдам')
async def show_help(message: Message, state: FSMContext):
    await message.answer(
    "Тарзи истифодаи бот: \n\n"
    "🔎Ҷустуҷӯ бо ID;\n- Рақами филмро нависед, трейлер\n  ва филм хоҳад омад.\n"
    "📋Руйхат;\n- Рӯйхати ҳамаи филмҳои мо.\n\n"
    "/start - бозгашт ба аввал..."
    )
    
    
    
@router.message(F.text == '🧹Тозакуни')
async def clear(message: Message, state: FSMContext):
    if not is_admin(message):
        return
    await state.set_state(ClearMovie.movie_id)
    await message.answer("ID-и филмҳоеро, ки мехоҳед пок созед, нависед: ")
    
@router.message(ClearMovie.movie_id)
async def delete_word(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.answer("Танҳо рақам фиристед! ")
        return
    
    movie_id = int(message.text)
    deleted = clear_movie_id(movie_id)
    
    if deleted:
        await message.answer(f"Филмҳои таҳти ID-и {movie_id} ҳазв гардиданд. ")
        await state.clear()
    else:
        await message.answer(f"Таҳти ID-и {movie_id} ҳеҷ филме ёфт нашуд. ")

@router.message(F.text == '🔎Ҷустуҷӯ бо ID')
async def start_find(message: Message, state: FSMContext):
    await state.set_state(FindMovie.movie_id)
    await message.answer("ID-и филмро ворид намоед: ")
    
async def is_subscribed(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
    except Exception:
        return False
    return member.status in ("member", "administrator", "creator")


def sub_keyboard(movie_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Обуна шудан", url=CHANNEL_LINK)],
        [InlineKeyboardButton(text="Санҷидан", callback_data=f"check:{movie_id}")]
    ])


def episodes_keyboard(movie_id: int, total: int):
    buttons = [
        InlineKeyboardButton(text=str(n), callback_data=f"ep:{movie_id}:{n}")
        for n in range(1, total + 1)
    ]
    rows = [buttons[i:i + 5] for i in range(0, len(buttons), 5)]
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_main(msg: Message, row):
    """Филм ё тугмаҳои қисмҳои сериал."""
    if row[6] == "serial":
        total = count_episodes(row[0])
        if total == 0:
            await msg.answer("Қисмҳо ҳанӯз илова нашудаанд.")
            return
        await msg.answer("Қисмро интихоб кунед:", reply_markup=episodes_keyboard(row[0], total))
    else:
        await msg.answer_video(video=row[3], caption=row[4] or None)


@router.message(FindMovie.movie_id)
async def get_find(message: Message, state: FSMContext, bot: Bot):
    if not message.text or not message.text.isdigit():
        await message.answer("Танҳо рақам фиристед: ")
        return

    movie_id = int(message.text)
    row = find_movie_db(movie_id)
    if not row:
        await message.answer(f"Бо ID-и {movie_id} филм ёфт нашуд. Лутфан ID-и дигар нависед: ")
        return

    await state.clear()
    await message.answer_video(video=row[1], caption=row[2] or None)

    user_id = message.from_user.id if message.from_user else 0
    if is_admin(message) or await is_subscribed(bot, user_id):
        await send_main(message, row)
    else:
        await message.answer(
            "Барои тамошои филм нахуст ба канал обуна шавед ва сипас тугмаи «Санҷидан»-ро пахш намоед. ",
            reply_markup=sub_keyboard(movie_id)
        )


@router.callback_query(F.data.startswith("check:"))
async def check_sub(callback: CallbackQuery, bot: Bot):
    if not callback.data or not isinstance(callback.message, Message):
        return
    movie_id = int(callback.data.split(":")[1])

    if not await is_subscribed(bot, callback.from_user.id):
        await callback.answer("Шумо ҳанӯз обуна нашудаед!", show_alert=True)
        return

    row = find_movie_db(movie_id)
    if row:
        await send_main(callback.message, row)
    await callback.answer()


@router.callback_query(F.data.startswith("ep:"))
async def send_episode(callback: CallbackQuery, bot: Bot):
    if not callback.data or not isinstance(callback.message, Message):
        return
    _, movie_id, num = callback.data.split(":")
    if callback.from_user.id not in ADMIN_IDS and not await is_subscribed(bot, callback.from_user.id):
        await callback.answer("Аввал ба канал обуна шавед!", show_alert=True)
        return
    ep = get_episode_db(int(movie_id), int(num))
    if ep:
        await callback.message.answer_video(video=ep[0], caption=ep[1] or None)
    await callback.answer()

@router.message(F.text == '📥Дохилкуни')
async def start_add(message: Message, state: FSMContext):
    if not is_admin(message):
        return
    await state.set_state(AddMovie.movie_id)
    await message.answer("ID-и филмро ворид намоед: ")

@router.message(AddMovie.movie_id)
async def get_add(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.answer("Танҳо адади бутун фиристед: ")
        return

    movie_id = int(message.text)
    if find_movie_db(movie_id):
        await message.answer(f"ID-и {movie_id} аллакай мавҷуд аст. ID-и дигар нависед: ")
        return

    await state.update_data(movie_id=movie_id)
    await state.set_state(AddMovie.title)
    await message.answer("Номи филм ё сериалро нависед: ")


@router.message(AddMovie.title)
async def get_title(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("Танҳо матн фиристед: ")
        return
    await state.update_data(title=message.text.strip())
    await state.set_state(AddMovie.kind)
    await message.answer("Навъро интихоб кунед:\n1 - Филм\n2 - Сериал ")


@router.message(AddMovie.kind)
async def get_kind(message: Message, state: FSMContext):
    if message.text not in ("1", "2"):
        await message.answer("Танҳо 1 (филм) ё 2 (сериал) нависед: ")
        return
    await state.update_data(kind="film" if message.text == "1" else "serial")
    await state.set_state(AddMovie.trailer_file_id)
    await message.answer("Акнун трейлерро аз канали Телеграм фиристед: ")


@router.message(AddMovie.trailer_file_id)
async def get_trailer(message: Message, state: FSMContext):
    if not message.video:
        await message.answer("Хатогӣ! Лутфан танҳо видео равон кунед: ")
        return

    await state.update_data(
        trailer_file_id=message.video.file_id,
        trailer_caption=message.caption or ""
    )
    data = await state.get_data()
    if data.get("kind") == "serial":
        await state.set_state(AddMovie.episodes)
        await message.answer("Трейлер қабул шуд! Қисми 1-ро фиристед. Пас аз ирсоли ҳамаи қисмҳо /tamom нависед: ")
    else:
        await state.set_state(AddMovie.movie_file_id)
        await message.answer("Трейлер қабул шуд! Акнун худи филмро фиристед: ")


@router.message(AddMovie.movie_file_id)
async def get_movie(message: Message, state: FSMContext):
    if not message.video:
        await message.answer("Хатогӣ! Лутфан танҳо видео равон кунед: ")
        return

    await state.update_data(
        movie_file_id=message.video.file_id,
        movie_caption=message.caption or ""
    )
    data = await state.get_data()

    add_movie_db(
        movie_id=data["movie_id"],
        title=data["title"],
        kind="film",
        trailer_file_id=data["trailer_file_id"],
        trailer_caption=data["trailer_caption"],
        movie_file_id=data["movie_file_id"],
        movie_caption=data["movie_caption"]
    )

    await state.clear()
    await message.answer(f"Филм бо ID-и {data['movie_id']} бо муваффақият ба пойгоҳи додаҳо дохил карда шуд! ")


@router.message(AddMovie.episodes)
async def get_episode(message: Message, state: FSMContext):
    data = await state.get_data()
    eps = data.get("episodes", [])

    if message.text and message.text.strip().lower() == "/tamom":
        if not eps:
            await message.answer("Ҳанӯз ҳеҷ қисме сапт нашудааст. Қисми 1-ро фиристед: ")
            return
        add_movie_db(
            movie_id=data["movie_id"],
            title=data["title"],
            kind="serial",
            trailer_file_id=data["trailer_file_id"],
            trailer_caption=data["trailer_caption"],
            movie_file_id="",
            movie_caption=""
        )
        for num, (file_id, caption) in enumerate(eps, start=1):
            add_episode_db(data["movie_id"], num, file_id, caption)
        await state.clear()
        await message.answer(f"Сериал бо ID-и {data['movie_id']} сабт гардид ({len(eps)} қисм).")
        return

    if not message.video:
        await message.answer("Хатогӣ! Танҳо видео равон кунед ё /tamom нависед: ")
        return

    eps.append([message.video.file_id, message.caption or ""])
    await state.update_data(episodes=eps)
    (f"Қисми {len(eps)}-ум қабул шуд. Қисми навбатӣ ё /tamom: ")
    
@router.message(F.text == '📝Ивазкуни')
async def start_edit(message: Message, state: FSMContext):
    if not is_admin(message):
        return
    await state.set_state(EditMovie.movie_id)
    await message.answer("ID-и филмеро, ки иваз кардан мехоҳед, нависед: ")

FILM_ACTIONS = {
    "1": ("trailer_file_id", "Трейлерро аз нав равон кунед: "),
    "2": ("trailer_caption", "Матни нави трейлерро нависед: "),
    "3": ("movie_file_id", "Филмро аз нав равон кунед: "),
    "4": ("movie_caption", "Матни нави филмро нависед: "),
    "5": ("title", "Номи навро нависед: "),
}

SERIAL_ACTIONS = {
    "1": ("trailer_file_id", "Трейлерро аз нав равон кунед: "),
    "2": ("trailer_caption", "Матни нави трейлерро нависед: "),
    "3": ("title", "Номи навро нависед: "),
    "4": ("add_eps", "Қисмҳои навро як-як равон кунед. Баъд /tamom нависед: "),
    "5": ("replace_ep", "Рақами қисмро нависед (кадомро иваз мекунед): "),
    "6": ("delete_ep", "Рақами қисмро нависед (кадомро нест мекунед): "),
}


@router.message(EditMovie.movie_id)
async def get_edit_id(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.answer("Танҳо рақам фиристед: ")
        return

    movie_id = int(message.text)
    row = find_movie_db(movie_id)
    if not row:
        await message.answer(f"Бо ID-и №-{movie_id} чизе ёфт нашуд. ID-и дигар фиристед. ")
        return

    kind = row[6]
    await state.update_data(movie_id=movie_id, kind=kind)
    await state.set_state(EditMovie.side)

    if kind == "serial":
        menu = (
            "1 - Трейлер (Видео)\n"
            "2 - Матни Трейлер (Caption)\n"
            "3 - Ном\n"
            "4 - Қисми нав илова кардан\n"
            "5 - Қисмро иваз кардан\n"
            "6 - Қисмро нест кардан\n\n"
            "Рақами лозимаро нависед (1 то 6): "
        )
    else:
        menu = (
            "1 - Трейлер (Видео)\n"
            "2 - Матни Трейлер (Caption)\n"
            "3 - Филм (Видео)\n"
            "4 - Матни Филм (Caption)\n"
            "5 - Ном\n\n"
            "Рақами лозимаро нависед (1 то 5): "
        )
    await message.answer(f"«{row[5] or 'Номаълум'}» пайдо шуд.\n\nКадом бахш ё қисмро мехоҳед иваз кунем? \n" + menu)


@router.message(EditMovie.side)
async def get_edit_side(message: Message, state: FSMContext):
    data = await state.get_data()
    actions = SERIAL_ACTIONS if data.get("kind") == "serial" else FILM_ACTIONS
    choice = actions.get(message.text or "")
    if not choice:
        await message.answer(f"Хатогӣ! Лутфан танҳо рақамҳои 1 то {len(actions)}-ро ворид кунед: ")
        return

    side, prompt = choice
    await state.update_data(side=side)
    if side == "add_eps":
        await state.update_data(new_eps=[])
        await state.set_state(EditMovie.add_eps)
    elif side in ("replace_ep", "delete_ep"):
        await state.set_state(EditMovie.ep_num)
    else:
        await state.set_state(EditMovie.new_item)
    await message.answer(prompt)


@router.message(EditMovie.new_item)
async def get_edit_text(message: Message, state: FSMContext):
    data = await state.get_data()
    side = data.get("side")
    movie_id = data.get("movie_id")
    if movie_id is None or side is None:
        await state.clear()
        await message.answer("Хатогӣ рух дод, лутфан амалро аз нав оғоз намоед. ")
        return

    if side in ("trailer_file_id", "movie_file_id"):
        if not message.video:
            await message.answer("Хатогӣ! Лутфан танҳо видео равон кунед: ")
            return
        new_value = message.video.file_id
    else:
        new_value = message.text or ""
        if not new_value:
            await message.answer("Хатогӣ! Лутфан танҳо матн фиристед: ")
            return

    update_movie_db(movie_id, side, new_value)
    await state.clear()
    await message.answer("Бо муваффақият тағйир дода шуд! ")


@router.message(EditMovie.add_eps)
async def get_new_eps(message: Message, state: FSMContext):
    data = await state.get_data()
    new_eps = data.get("new_eps", [])
    movie_id = data["movie_id"]

    if message.text and message.text.strip().lower() == "/tamom":
        if not new_eps:
            await state.clear()
            await message.answer("Қисми нав илова нагардид. ")
            return
        start = count_episodes(movie_id)
        for num, (file_id, caption) in enumerate(new_eps, start=start + 1):
            add_episode_db(movie_id, num, file_id, caption)
        await state.clear()
        await message.answer(f"{len(new_eps)} қисм илова гардид. Дар маҷмӯъ: {start + len(new_eps)} қисм. ")
        return

    if not message.video:
        await message.answer("Хатогӣ! Танҳо видео равон кунед ё /tamom нависед: ")
        return

    new_eps.append([message.video.file_id, message.caption or ""])
    await state.update_data(new_eps=new_eps)
    await message.answer(f"Қисми нави №-{len(new_eps)} қабул шуд. Қисми баъдӣ ё /tamom: ")

@router.message(EditMovie.ep_num)
async def get_ep_num(message: Message, state: FSMContext):
    data = await state.get_data()
    movie_id = data["movie_id"]


    if not message.text or not message.text.isdigit():
        await message.answer("Танҳо рақам фиристед: ")
        return

    num = int(message.text)
    total = count_episodes(movie_id)
    if num < 1 or num > total:
        await message.answer(f"Чунин қисм вуҷуд надорад. Дар ин сериал {total} қисм мавҷуд аст. Рақами дигар нависед: ")
        return

    if data.get("side") == "delete_ep":
        delete_episode_db(movie_id, num)
        await state.clear()
        await message.answer(f"Қисми {num}-ум ҳазф гардид. Шумораи қисмҳои баъдӣ як адад кам шуд. ")
        return

    await state.update_data(ep_num=num)
    await state.set_state(EditMovie.ep_video)
    await message.answer(f"Қисми {num}-и навро (видео бо шарҳ) фиристед: ")


@router.message(EditMovie.ep_video)
async def get_ep_video(message: Message, state: FSMContext):
    if not message.video:
        await message.answer("Хатогӣ! Танҳо видео равон кунед: ")
        return
    data = await state.get_data()
    update_episode_db(data["movie_id"], data["ep_num"], message.video.file_id, message.caption or "")
    await state.clear()
    await message.answer(f"Қисми {data['ep_num']}-ум бомуваффақият иваз карда шуд! ")

# ---------- гапҳои беҳуда: ОХИРИН ҳандлер бошад ----------
last_warn: dict[int, float] = {}


@router.message()
async def unknown(message: Message):
    user_id = message.from_user.id if message.from_user else 0
    now = time.time()
    if now - last_warn.get(user_id, 0) < 5:
        return  # корбар пай дар пай менависад: ҷавоби такрорӣ намедиҳем
    last_warn[user_id] = now
    await message.answer(
        "⚠️ Ин амал ба ин тарз иҷро намешавад. \n\n"
        "Агар филм мехоҳед: аввал тугмаи «🔎Ҷустуҷӯ бо ID»-ро зер кунед, баъд рақами (ID) филмро равон кунед.\n"
        "Агар рӯйхат лозим бошад: тугмаи «📋Руйхат»-ро зер кунед.\n"
        "Агар ёрдам лозим бошад: тугмаи «ℹ️Ёрдам»-ро зер кунед.\n"
        "Барои бозгашт /start нависед.",
        reply_markup=get_keyboard(user_id)
    )