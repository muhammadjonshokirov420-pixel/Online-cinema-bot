from aiogram.fsm.state import State, StatesGroup


class AddMovie(StatesGroup):
    movie_id = State()
    title = State()          # нав: номи филм/сериал
    kind = State()           # нав: 1 - филм, 2 - сериал
    trailer_file_id = State()
    trailer_caption = State()
    movie_file_id = State()
    movie_caption = State()
    episodes = State()       # нав: қабули қисмҳои сериал


class ClearMovie(StatesGroup):
    movie_id = State()


class FindMovie(StatesGroup):
    movie_id = State()


class EditMovie(StatesGroup):
    movie_id = State()
    side = State()
    new_item = State()
    ep_num = State()         # нав: рақами қисми сериал
    ep_video = State()
    add_eps = State()