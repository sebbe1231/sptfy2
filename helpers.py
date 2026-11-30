from rich_pixels import Pixels
from PIL import Image
import requests

def ascii_cover (url: str, width: int, height: int):
    with Image.open(requests.get(url=url, stream=True).raw) as image:
        pixel = Pixels.from_image(image, resize=(width, height))

    return pixel