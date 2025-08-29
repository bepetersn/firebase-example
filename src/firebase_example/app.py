import os
import json
from typing import Any, Optional, Union
from uuid import uuid4
from collections import OrderedDict

import firebase_admin
from firebase_admin import credentials, db
from flask import Flask, render_template, request


app = Flask(__name__)
app.config['SECRET_KEY'] = uuid4().hex

PROJECT_DIR = os.getcwd()
creds = credentials.Certificate(f"{PROJECT_DIR}/serviceAccountKey.json")
firebase_admin.initialize_app(creds, {
    'databaseURL': 'https://fir-example-72d9c-default-rtdb.firebaseio.com/'
})


# Define a constant for the database path
CONNECTFOUR_DB_PATH = '/rk9/apps/0/connectfour'


# Data Layer

def find_game_by_title(title: str) -> Optional[dict]:
    """Query games by title from the RTDB."""
    games_ref = db.reference(f"{CONNECTFOUR_DB_PATH}/server/games")
    games: Optional[dict] = games_ref.order_by_child('title').equal_to(title).get()  # type: ignore
    try:
        return list(games.values())[0] if isinstance(games, dict) else None
    except IndexError as e:
        print(f"Error fetching game by title '{title}': {e}")
        return None


def new_connectfour_game_session(title: str) -> str:
    # Create a new game for new user 
    game = {
        "title": title,
        "created_at": {".sv": "timestamp"},  # RTDB timestamp constant
        "board": "0000000/" * 6,  # A 7x6 board (7 columns, 6 rows)
        "current_player": 1,
        "status": "ongoing",
        "moves": [],
    }
    games_ref = db.reference(f"{CONNECTFOUR_DB_PATH}/server/games")
    # NOTE: Below: This is the correct type to use (don't serialize)
    games_ref.push(game) # Save the game to RTDB as JSON  # type: ignore
    return render_template('connectfour/index.html', game=game)


# Routes


@app.route("/")
def index():
    return render_template('index.html')


@app.route("/cities/")
def cities():
    name = request.args.get("name", "").strip()
    print(f"Fetching city: {name}")
    city_title = name.title()
    ref = db.reference('cities')
    cities = ref.order_by_child('name').equal_to(city_title).get()
    city_data = next(iter(cities.values()), None) if isinstance(cities, dict) else None

    if city_data:
        return render_template('cities.html', name=city_title, data=city_data)
    else:
        return render_template('cities.html', name="World")


@app.route("/connectfour/")
def connectfour():
    return render_template('connectfour/index.html', game=None)


@app.route("/connectfour/game/", methods=["PUT"])
def connectfour_game():
    game_title = request.form.get("game_title", "").strip()
    if not game_title:
        return new_connectfour_game_session(game_title)

    else:
        # Fetch user's game data from RTDB
        game = find_game_by_title(game_title)
        if not game:
            # Create a new game document
            return new_connectfour_game_session(game_title)
        else:
            # A PUT request to an existing game would unintuitively
            # JUST return the game info snippet for that existing game.
            return render_template('connectfour/just_game_info.html', game=game)


@app.route("/connectfour/game/edit/")
def connectfour_game_edit():
    return render_template('connectfour/game_edit_form.html', game=None)
