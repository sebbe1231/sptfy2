import requests
import base64
import auth
import helpers
import asyncio
from screens import playlistScreen, homeScreen
from os import environ
from textual.app import App, ComposeResult
from textual.color import Color
from textual import on
from textual.containers import ScrollableContainer, Container, Horizontal, Vertical, Center
from textual.validation import Number, ValidationResult, Validator, Function
from textual.widgets import Header, Footer, Input, Label, Pretty, Button, Static, ProgressBar
from textual.reactive import reactive
from textual.screen import ModalScreen, Screen
from textual.events import Click
from textual import worker
import textual.errors
import datetime
from rich_pixels import Pixels

class CoverDisplay(Static):
    """Custom cover display widget"""

    # cover_art = reactive("None")

    # def watch_cover_art(self):
    #     cover = self.cover_art
    #     self.update(str(cover))

    def compose(self):
        yield Center(Label("None", id="cover-display"))

class SongDisplay(Static):
    """Custom song display widget"""

    song_name = reactive("song - artist")

    def watch_song_name(self):
        name = self.song_name
        self.update(str(name))

class PlaylistDisplay(Static):
    """Custom playlist display widget"""

    BORDER_TITLE = "Playlists"
    
    playlist_list = reactive({})

    def watch_playlist_list(self):
        playlists = self.playlist_list
        if playlists:
            self.border_subtitle = f"{str(playlists["total"])} playlists"
            for idx, i in enumerate(playlists["items"]):
                self.query_one("#playlist-cnt").mount(
                    Center(
                        Button(str(i["name"]), name=i["id"], classes=("playlist-box"), id="playlist-item"),
                        
                    )
                ) 

    def compose(self):
        yield ScrollableContainer(id="playlist-cnt")

class SongController(Static):
    """Custom widget for song controllers"""

    def compose(self):
        yield Button("Repeat")
        yield Button("Back", id="back-btn")
        yield Button("Pause", id="pause-btn", classes="hide")
        yield Button("Play", id="play-btn")
        yield Button("Next", id="next-btn")
        yield Button("Shuffle")

class SearchController(Static):
    """Custom widget for the search controllers"""

    def compose(self):
        yield Input(placeholder="Search...", id="search")
        yield Button("Search", id="search-btn")

class SongProgress(Static):

    song_prog_length = reactive([datetime.timedelta(seconds=1), datetime.timedelta(seconds=1)])
        

    def watch_song_prog_length(self):
        prog_length = self.song_prog_length
        self.query_one("#song-progress").update(total=prog_length[0].total_seconds(), progress=prog_length[1].total_seconds())
        
        self.query_one("#song-progress-label").update(f"{str(prog_length[1])[2:7]} / {str(prog_length[0])[2:7]}")

    def compose(self):
        yield Center(ProgressBar(show_eta=False, show_percentage=False, id="song-progress"))
        yield Center(Label(id="song-progress-label"))

class MainWidget(Static):
    def compose(self):
        yield SearchController()
        yield CoverDisplay()
        yield Center(SongDisplay())
        yield Center(SongProgress())
        yield SongController()
            
class AuthWidget(ModalScreen):
    """Widget for AUTH"""

    def pop_widget(self):
        self.pop_screen()

    def compose(self):
        with ScrollableContainer(id="auth-cnt"):
            yield Label("Input the entire string of code from the http://localhost:8080 redirect URL")
            yield Label("The code is EVERYTHING after \"http://localhost:8080/?code=\" in the URL")
            yield Input(placeholder="Input code...", id="auth-input")
            yield Button("Confirm", id="auth-button")
            yield Label("Invalid Code!", classes="error hide", id="auth-error")

class DevicesWidget(Static):

    devices = reactive({})
    BORDER_TITLE = "Devices"


    def watch_devices(self):
        device = self.devices
        for i in device:
            self.query_one("#device-cnt").mount(
                Center(
                    Label(i["name"], classes=(f"device-box {"text-success" if i["is_active"] == True else "text-error"}"))
                )
            )


    def compose(self):
        yield ScrollableContainer(id="device-cnt")
