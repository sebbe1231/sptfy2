import requests
import base64
import auth
import helpers
import asyncio
from screens.homeScreen import *
from screens import playlistScreen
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

print("Loading SPTFY UI!")

class Sptfy(App):
    """A Textual app to manage stopwatches."""

    CSS_PATH = "sptfy2.tcss"

    BINDINGS = [("d", "toggle_dark", "Toggle dark mode")]

    SCREENS = {
        "playlist": playlistScreen.PlaylistScreen
    }

    def __init__(self):
        super().__init__()

        self.spotify_api = auth.SpotifyAPI.load_saved()
        self.playlist_screen = playlistScreen.PlaylistScreen
    
    ##################################################
    # HELPFUL FUNCTIONS
    ##################################################

    async def refresh_front_page(self):
        res = self.spotify_api.get_playback()

        if res.status_code == 204:
            self.is_playing = False
            return

        res = res.json()
        self.is_playing = True

        self.query_one(SongDisplay).song_name = f"{res["item"]["name"]} - {res["item"]["artists"][0]["name"]}"

        length = datetime.timedelta(milliseconds=int(res["item"]["duration_ms"]))
        prog = datetime.timedelta(milliseconds=int(res["progress_ms"]))
        self.song_length = length
        self.song_prog = prog

        cover_width = self.query_one("#cover-display").content_size.width
        cover = res["item"]["album"]["images"][0]["url"]

        ascii_cover = helpers.ascii_cover(url=cover, width=cover_width, height=cover_width)

        self.query_one("#cover-display").update(ascii_cover)
    
    # Sptfy() on_mount
    async def on_mount(self):
        self.song_length = datetime.timedelta(seconds=1)
        self.song_prog = datetime.timedelta(seconds=1)
        self.is_playing = False

        if not self.spotify_api.has_token():
            self.push_screen(AuthWidget())
            self.spotify_api.auth()
        else:
            self.run_worker(self.reauth_worker())

        self.prog_worker = self.run_worker(self.progress_worker())
    
    # App toggle darkmode function
    def action_toggle_dark(self) -> None:
        """An action to toggle dark mode."""
        self.dark = not self.dark

    
    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        
        yield Header(show_clock=True)
        yield Footer()
        with ScrollableContainer(id="sptfy-cnt"):
            with Container(id="right-cnt"):
                yield PlaylistDisplay()
                yield DevicesWidget()
            yield MainWidget()

    ###############################
    # WORKERS FOR SPTFY
    ###############################

    # Playback worker
    async def playback_worker(self):
        while True:
            await self.refresh_front_page()
            await asyncio.sleep(5)

    # Reauth worker
    async def reauth_worker(self):
        if self.spotify_api.get_token_tl() <= 0:
            self.spotify_api.reauth()
            self.query_one(DevicesWidget).devices = self.spotify_api.get_devices()["devices"]
            await self.get_playlists()
        else:
            self.query_one(DevicesWidget).devices = self.spotify_api.get_devices()["devices"]
            await self.get_playlists()
            await asyncio.sleep(self.spotify_api.get_token_tl())

        while True:
            await asyncio.sleep(3540)
            self.spotify_api.reauth()

    
    # Song progrss worker, run and cancel on play and pause
    async def progress_worker(self):
        while self.is_playing:
            self.song_prog = self.song_prog + datetime.timedelta(seconds=1)
            self.query_one(SongProgress).song_prog_length = [self.song_length, self.song_prog]

            if self.song_prog.total_seconds() > self.song_length.total_seconds():
                await self.refresh_front_page()

            await asyncio.sleep(1)

    #########################################
    #########################################


    
    # Auth modal button and input subbit detection
    @on(Button.Pressed, "#auth-button")
    @on(Input.Submitted, "#auth-input")
    async def auth_popup(self):

        auth_input = self.query_one("#auth-input")

        token = self.spotify_api.auth_token(str(auth_input.value))

        if "error" in token:
            self.query_one("#auth-error").add_class("show")
        
        else:
            self.run_worker(self.reauth_worker())
            self.run_worker(self.playback_worker())
            self.app.pop_screen()
            self.notify("Authentication Successful!")
            
            
    # Search button and input subbit detection
    @on(Button.Pressed, "#search-btn")
    @on(Input.Submitted, "#search")
    def accept_search_term(self):
        pass
    
    # Play button clock detection function
    @on(Button.Pressed, "#play-btn")
    async def play_song(self):
        res = self.spotify_api.start_playback()

        if res.status_code == 404:
            return self.notify("No available devices!", severity="error")

        await self.refresh_front_page()

        self.query_one("#play-btn").add_class("hide")
        self.query_one("#pause-btn").remove_class("hide")
        # self.prog_worker = self.run_worker(self.progress_worker())
        self.is_playing = True


    @on(Button.Pressed, "#pause-btn")
    async def pause_song(self):
        res = self.spotify_api.pause_playback()

        if res.status_code == 404:
            return self.notify("No available devices!", severity="error")

        await self.refresh_front_page()

        self.query_one("#pause-btn").add_class("hide")
        self.query_one("#play-btn").remove_class("hide")
        # self.prog_worker.cancel()
        self.is_playing = False


    @on(Button.Pressed, "#back-btn")
    async def back_song(self):
        res = self.spotify_api.back_playback()

        if res.status_code == 404:
            return self.notify("No available devices!", severity="error")
        
        await self.refresh_front_page()


    @on(Button.Pressed, "#next-btn")
    async def next_song(self):
        res = self.spotify_api.next_playback()

        if res.status_code == 404:
            return self.notify("No available devices!", severity="error")

        await self.refresh_front_page()


    async def get_playlists(self):
        res = self.spotify_api.get_playlists()

        self.query_one(PlaylistDisplay).playlist_list = res


    @on(Button.Pressed, "#back-pop-screen")
    def go_back(self):
        self.pop_screen()
        

    @on(Button.Pressed, "#playlist-item")
    def playlist_click(self, event: Button.Pressed):
        self.prog_worker.cancel()
        self.playlist_screen.playlist_id = event.button.name
        self.push_screen("playlist")
        
    

    


if __name__ == "__main__":
    app = Sptfy()
    app.run()