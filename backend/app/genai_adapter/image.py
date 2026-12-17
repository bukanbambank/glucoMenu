import os
import logging
import uuid
from pathlib import Path

import replicate
import requests
from dotenv import load_dotenv

log = logging.getLogger(__name__)

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)

MEDIA_DIR = Path(__file__).resolve().parents[3] / "backend" / "media" / "images"


def generate_slot_image(slot_name: str, image_prompt: str) -> str | None:
    """
    Generate gambar menu menggunakan Replicate AI (black-forest-labs/flux-2-pro).
    Mengembalikan relative URL (/media/images/filename.jpg/png) atau None jika gagal.
    """
    load_dotenv(ENV_PATH, override=True)
    api_token = os.environ.get("REPLICATE_API_TOKEN")

    if not api_token:
        log.warning("Kredensial REPLICATE_API_TOKEN belum diset di .env / environment.")
        return None

    try:
        log.info(f"Mulai generate gambar via Replicate (flux-2-pro) untuk slot '{slot_name}'...")
        client = replicate.Client(api_token=api_token)

        output = client.run(
            "black-forest-labs/flux-2-pro",
            input={
                "prompt": image_prompt,
                "aspect_ratio": "1:1",
                "output_format": "jpg",
                "prompt_upsampling": False,
            },
        )

        img_data = None
        if hasattr(output, "read"):
            img_data = output.read()
        elif isinstance(output, list) and len(output) > 0:
            first = output[0]
            if hasattr(first, "read"):
                img_data = first.read()
            else:
                resp = requests.get(str(first), timeout=60)
                if resp.status_code == 200:
                    img_data = resp.content
        elif isinstance(output, str):
            resp = requests.get(output, timeout=60)
            if resp.status_code == 200:
                img_data = resp.content
        elif output:
            resp = requests.get(str(output), timeout=60)
            if resp.status_code == 200:
                img_data = resp.content

        if not img_data:
            log.warning(f"Replicate tidak mengembalikan data gambar untuk {slot_name}: {output}")
            return None

        # Deteksi format gambar dari magic bytes
        if img_data.startswith(b"\xff\xd8\xff"):
            ext = "jpg"
        elif img_data.startswith(b"\x89PNG"):
            ext = "png"
        elif img_data.startswith(b"RIFF") and b"WEBP" in img_data[:16]:
            ext = "webp"
        else:
            ext = "jpg"

        os.makedirs(MEDIA_DIR, exist_ok=True)
        filename = f"menu_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = MEDIA_DIR / filename

        with open(filepath, "wb") as f:
            f.write(img_data)

        log.info(f"Berhasil generate gambar Replicate: {filename}")
        return f"/media/images/{filename}"

    except Exception as e:
        log.warning(f"Error generate gambar Replicate untuk slot {slot_name}: {e}")
        return None
