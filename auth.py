import base64
import requests
from os import environ
import json
import datetime
import threading
import time
from dataclasses import dataclass
import webbrowser
from urllib.parse import urlencode


class SpotifyAPI:
    def __init__(self, client_id, client_secret):
        print("Getting Spotify API token...")

        self.scopes = """ugc-image-upload 
        user-read-playback-state 
        user-modify-playback-state 
        user-read-currently-playing 
        app-remote-control 
        playlist-read-private 
        playlist-read-collaborative 
        playlist-modify-private 
        playlist-modify-public 
        user-follow-modify 
        user-follow-read 
        user-read-playback-position 
        user-top-read 
        user-read-recently-played 
        user-library-modify 
        user-library-read 
        user-read-email"""

        self.redirect_uri = "http://127.0.0.1:8080"
        self.client_id = client_id
        self.client_secret = client_secret
        self.token_url = "https://accounts.spotify.com/authorize?"

    @classmethod
    def load_saved(cls):
        return cls(environ["CLIENT_ID"], environ["CLIENT_SECRET"])
    
    def auth(self) -> None:
        """Run Auth, directs to spotify"""

        auth_header = {
            "client_id" : self.client_id,
            "response_type" : "code",
            "redirect_uri" : self.redirect_uri,
            "scope" : self.scopes
        }

        return webbrowser.open("https://accounts.spotify.com/authorize?" + urlencode(auth_header))
    
    def auth_token(self, code: str) -> dict:
        """Get auth token, requires code from SpotifyAPI.auth()"""

        encoded_credentials = base64.b64encode(self.client_id.encode() + b':' + self.client_secret.encode()).decode("utf-8")

        token_headers = {
            "Authorization": f"Basic {encoded_credentials}",
            "Content-Type": "application/x-www-form-urlencoded"
        }

        token_data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri
        }

        req = requests.post("https://accounts.spotify.com/api/token", data=token_data, headers=token_headers)

        print(f"API token post returned: {req.status_code}")

        if "error" in req.json():
            return req.json()

        self.access_token = req.json()
        self.access_token["created"] = datetime.datetime.now(datetime.UTC).timestamp()

        with open("cache.json", "w") as f:
            json.dump(self.access_token, f)
        
        return self.access_token
    
    def has_token(self) -> bool:
        """Check if user has token in cache"""
        try:
            with open("cache.json", "r") as f:
                self.access_token = json.load(f)
                return True
        
        except FileNotFoundError:
            return False

    def reauth(self) -> dict:
        """Reauth token"""

        url = "https://accounts.spotify.com/api/token"
        refresh_token = ""
        encoded_credentials = base64.b64encode(self.client_id.encode() + b':' + self.client_secret.encode()).decode("utf-8")
        
        refresh_headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {encoded_credentials}"
        }

        with open("cache.json", "r") as f:
            refresh_token = json.load(f)["refresh_token"]
        
        refresh_data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": self.client_id
        }

        req = requests.post(url, headers=refresh_headers, data=refresh_data)

        self.access_token = req.json()
        self.access_token["created"] = datetime.datetime.now(datetime.UTC).timestamp()
        if "refresh_token" not in req.json():
            self.access_token["refresh_token"] = refresh_token

        with open("cache.json", "w") as f:
            json.dump(self.access_token, f)
        
        return self.access_token

    def get_token(self) -> dict:
        """Get SpotifyAPI token dict"""

        access_token = {}

        with open("cache.json", "r") as f:
            access_token = json.load(f)
            self.access_token = access_token
        
        return access_token

    def get_token_tl(self) -> float:
        """Get the amount of time left on the token"""

        time_left = 0.0

        with open("cache.json", "r") as f:
            date_created = json.load(f)["created"]
            expire = datetime.datetime.fromtimestamp(date_created) + datetime.timedelta(minutes=59)
            time_left = expire.timestamp() - datetime.datetime.now(datetime.UTC).timestamp()

        return time_left

    def get_devices(self):
        """Get available devices"""
        token = {}

        with open("cache.json", "r") as f:
                token = json.load(f)["access_token"]
            


        header = {"Authorization" : f"Bearer {token}"}
        url = "https://api.spotify.com/v1/me/player/devices"

        req = requests.get(url, headers=header)
        response = req.json()

        print(response)

        return response
    

    def get_track(self) -> dict:
        track_id = "7wL7Lb8Q3aYyq6gmRL0PZq"
        token = self.access_token["access_token"]

        url = f"https://api.spotify.com/v1/tracks/{track_id}"

        header = {
            "Authorization" : f"Bearer {token}"
        }

        req = requests.get(url, headers=header)

        return req.json()
    
    def start_playback(self):
        token = self.access_token["access_token"]

        header = {
            "Authorization" : f"Bearer {token}",
            "Content-Type": "application/json"
        }

        url = "https://api.spotify.com/v1/me/player/play"

        req = requests.put(url=url, headers=header)

        print(req.status_code)
        
        return req

    def get_playback(self) -> requests.Response:
        token = self.access_token["access_token"]

        header = {
            "Authorization" : f"Bearer {token}",
            "Content-Type": "application/json"
        }

        url = "https://api.spotify.com/v1/me/player"

        req = requests.get(url=url, headers=header)

        return req
    
    def pause_playback(self) -> None:
        """Pause playback"""

        token = self.access_token["access_token"]

        header = {
            "Authorization" : f"Bearer {token}"
        }

        url = "https://api.spotify.com/v1/me/player/pause"

        req = requests.put(url=url, headers=header)

        return req

    def back_playback(self):
        token = self.access_token["access_token"]

        header = {
            "Authorization" : f"Bearer {token}"
        }

        url = "https://api.spotify.com/v1/me/player/previous"

        req = requests.post(url=url, headers=header)

        return req

    def next_playback(self):
        token = self.access_token["access_token"]

        header = {
            "Authorization" : f"Bearer {token}"
        }

        url = "https://api.spotify.com/v1/me/player/next"

        req = requests.post(url=url, headers=header)

        return req
    
    def get_playlists(self):
        playlists_gotten = 0
        token = self.access_token["access_token"]

        header = {
            "Authorization" : f"Bearer {token}"
        }

        url = f"https://api.spotify.com/v1/me/playlists?limit=50&offset={playlists_gotten}"
        print(url)
        
        req = requests.get(url=url, headers=header).json()

        print(req)

        playlists_gotten = 50

        while playlists_gotten < req["total"]:
            url = f"https://api.spotify.com/v1/me/playlists?limit=50&offset={playlists_gotten}"

            temp_req = requests.get(url=url, headers=header).json()

            for i in temp_req["items"]:
                req["items"].append(i)

            playlists_gotten = playlists_gotten + 50

        return req