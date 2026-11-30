from textual.app import App, ComposeResult
from textual.color import Color
from textual import on
from textual.containers import ScrollableContainer, Container, Horizontal, Vertical, Center
from textual.validation import Number, ValidationResult, Validator, Function
from textual.widgets import Header, Footer, Input, Label, Pretty, Button, Static, ProgressBar
from textual.reactive import reactive
from textual.screen import ModalScreen, Screen
from textual import worker

class PlaylistScreen(Screen):
    def on_mount(self):
        self.playlist_id = ""

    def compose(self):
        yield Label(self.playlist_id)
        yield Button("back", id="back-pop-screen")
