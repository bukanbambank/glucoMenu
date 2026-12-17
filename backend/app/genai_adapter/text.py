import os
import logging
import json
from google import genai
from google.genai import types

log = logging.getLogger(__name__)


def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


# ---------------------------------------------------------------------------
# Label slot & kategori (untuk template dan prompt)
# ---------------------------------------------------------------------------
SLOT_LABEL = {
    "sarapan":       "Sarapan",
    "camilan_pagi":  "Camilan Pagi",
    "makan_siang":   "Makan Siang",
    "camilan_sore":  "Camilan Sore",
    "makan_malam":   "Makan Malam",
}

KATEGORI_LABEL = {
    "makanan pokok":   "Makanan Pokok",
    "sumber protein":  "Sumber Protein",
    "sayur":           "Sayur",
    "buah":            "Buah",
    "camilan":         "Camilan",
}


def _parse_items(items_detail: list[str]) -> dict[str, list[str]]:
    """
    Parsing items_detail format: "NamaMakanan (Kategori: kategori menu)"
    Kembalikan dict: {"makanan pokok": ["Nasi"], "sumber protein": ["Ayam"], ...}
    """
    result: dict[str, list[str]] = {}
    for item in items_detail:
        if " (Kategori: " in item:
            nama, rest = item.split(" (Kategori: ", 1)
            kat = rest.rstrip(")")
        else:
            nama = item
            kat = "lainnya"
        kat = kat.strip().lower()
        result.setdefault(kat, []).append(nama.strip())
    return result


def _build_kategori_str(kat_map: dict[str, list[str]]) -> str:
    """Rangkai dict kategori menjadi string bullet untuk prompt dan fallback."""
    parts = []
    for kat, names in kat_map.items():
        label = KATEGORI_LABEL.get(kat, kat.title())
        parts.append(f"{label}: {', '.join(names)}")
    return " | ".join(parts)


def _build_image_prompt(slot_label: str, kat_map: dict[str, list[str]]) -> str:
    """
    Buat fallback image_prompt terstruktur — TANPA AI.
    Menghindari halusinasi nasi jika makanan pokok bukan nasi dan menyatukan dalam SATU PIRING MAKAN.
    """
    dishes = []
    pokok_names = kat_map.get("makanan pokok", [])
    has_non_rice_carb = False
    pokok_str = ", ".join(pokok_names)

    for kat, names in kat_map.items():
        joined_names = ", ".join(names)
        if kat == "makanan pokok":
            if not any("nasi" in n.lower() or "beras" in n.lower() for n in names):
                has_non_rice_carb = True
                dishes.append(f"steamed/boiled {joined_names} (NOT rice)")
            else:
                dishes.append(f"steamed {joined_names}")
        elif any(k in joined_names.lower() for k in ["soto", "sup", "soup", "sayur bening", "sayur asem", "rawon"]):
            dishes.append(f"a small bowl of Indonesian {joined_names}")
        else:
            dishes.append(f"Indonesian {joined_names}")

    dishes_str = ", ".join(dishes)
    carb_rule = ""
    if has_non_rice_carb:
        carb_rule = f" CRITICAL: Absolutely NO white rice or rice grains anywhere. The staple carbohydrate is {pokok_str}, NOT rice."

    return (
        f"Professional culinary food photography of an Indonesian {slot_label} balanced single-plate meal. "
        f"All food components are neatly arranged together side by side on ONE SINGLE large round ceramic dinner plate in an authentic Indonesian 'Isi Piringku' presentation. "
        f"The single plate contains side by side: {dishes_str}.{carb_rule} "
        f"45-degree angle view, soft natural daylight, appetizing food styling, clean modern dining table, realistic textures, crisp 4k details. "
        f"CRITICAL: All components must be on ONE SINGLE plate. Do NOT separate food into multiple plates. STRICTLY ONLY the listed food items, no extra dishes, no white rice, no text, no watermarks."
    )


def generate_slot_explanation(
    slot_name: str,
    items_detail: list[str],
    energi: float,
    e_slot: float,
    serat: float,
) -> tuple[str, str]:
    """
    Generate penjelasan menu (FR-14) dan image_prompt menggunakan Gemini API.
    Jika gagal atau melanggar guardrail, kembalikan template fallback.

    Parameters
    ----------
    items_detail : list[str]
        Format: ["NamaMakanan (Kategori: kategori menu)", ...]
    """
    slot_label = SLOT_LABEL.get(slot_name, slot_name)
    persen_energi = round((energi / e_slot) * 100) if e_slot else 0

    kat_map = _parse_items(items_detail)
    kategori_rinci = _build_kategori_str(kat_map)
    fallback_image_prompt = _build_image_prompt(slot_label, kat_map)

    # Template fallback penjelasan — konsisten di semua slot
    fallback_text = (
        f"Menu {slot_label} ini terdiri dari {kategori_rinci}. "
        f"Total energi {energi:.0f} kkal ({persen_energi}% dari target slot), "
        f"dengan kandungan serat {serat:.1f} g. "
        f"Menu ini sudah sesuai pedoman Kemenkes RI (PNPK DMT2)."
    )

    client = get_gemini_client()
    if not client:
        log.warning("GEMINI_API_KEY tidak diset. Menggunakan fallback teks.")
        return fallback_text, fallback_image_prompt

    system_instruction = (
        "Anda adalah asisten gizi dan perancang prompt visual untuk aplikasi edukasi penderita Diabetes Melitus Tipe 2.\n"
        "Tugas Anda adalah menghasilkan dua hal:\n"
        "1. PENJELASAN ringkas (2-3 kalimat) dalam Bahasa Indonesia sesuai pedoman PNPK Kemenkes RI:\n"
        "   'Menu [nama slot] ini terdiri dari [daftar makanan per kategori]. "
        "Total energi [X] kkal ([Y]% target slot), serat [Z] g. "
        "Menu ini sesuai pedoman Kemenkes RI dan baik untuk penderita diabetes.'\n"
        "   - Jangan menambah, mengurangi, atau mengganti nama makanan.\n"
        "   - Gunakan kalimat yang hangat, edukatif, dan natural dalam Bahasa Indonesia.\n"
        "2. IMAGE_PROMPT dalam Bahasa Inggris untuk generator gambar AI fotorealistik (FLUX.2 Pro):\n"
        "   - ATURAN UTAMA PENATAAN HIDANGAN (SATU PIRING / SINGLE PLATE MEAL - SANGAT WAJIB):\n"
        "     Seluruh komponen menu (makanan pokok, sumber protein, sayur, dan buah) WAJIB disajikan bersama-sama di atas SATU PIRING BESAR BULAT KERAMIK YANG SAMA (gaya 'Isi Piringku' Kemenkes RI / Indonesian balanced single-plate meal).\n"
        "     DILARANG KERAS memisahkan setiap lauk, sayur, atau buah ke piring-piring kecil terpisah. Semua komponen ditata rapi berdampingan di atas satu piring makan tersebut. (Hanya hidangan berkuah banyak seperti sup/soto yang boleh disajikan dalam mangkuk kecil di samping piring).\n"
        "     Wajib sertakan kalimat tegas: 'All food components are neatly arranged together side by side on ONE SINGLE large round ceramic dinner plate. Do NOT separate food into multiple plates. Single plate presentation only.'\n"
        "   - ATURAN KHUSUS MAKANAN POKOK NON-BERAS (SANGAT KRUSIAL):\n"
        "     Banyak penderita diabetes mengonsumsi karbohidrat pokok alternatif (seperti ketela/singkong rebus, ubi, jagung, tiwul, kentang, soun/bihun, roti gandum).\n"
        "     JIKA makanan pokok BUKAN nasi beras:\n"
        "     Anda WAJIB menambahkan instruksi tegas di dalam image_prompt: "
        "'CRITICAL REQUIREMENT: Absolutely NO white rice, steamed rice, or rice grains anywhere in the image. The only staple carbohydrate on the plate is [nama bahan pokok dalam bahasa Inggris, contoh: boiled glass noodles / steamed yellow cassava chunks]. Do NOT generate rice.'\n"
        "   - KUALITAS FOTOGRAFI: 'Professional culinary food photography of an Indonesian balanced single-plate meal, 45-degree angle view, soft natural window lighting, shallow depth of field, appetizing food styling, clean modern dining table, realistic textures, crisp 4k details.'\n"
        "   - PENEGASAN AKHIR: 'STRICTLY ONLY ONE SINGLE DINNER PLATE. STRICTLY ONLY the listed food items. No extra side plates, no extra dishes, no white rice, no text, no watermarks.'\n"
        "GUARDRAIL KETAT: DILARANG menyebut obat, insulin, dosis, klaim kesembuhan, atau menambah bahan makanan baru di luar komposisi.\n"
        "KEMBALIKAN JSON persis dengan format: {\"penjelasan\": \"...\", \"image_prompt\": \"...\"}"
    )

    prompt = (
        f"Buat penjelasan dan image_prompt untuk menu {slot_label} berikut:\n"
        f"Komponen menu:\n{kategori_rinci}\n"
        f"Total Energi: {energi:.0f} kkal ({persen_energi}% dari target slot)\n"
        f"Total Serat: {serat:.1f} gram\n"
    )

    models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
    output_data = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                    max_output_tokens=750,
                    response_mime_type="application/json",
                ),
            )
            output_data = json.loads(response.text.strip())
            log.info(f"Gemini [{model_name}] berhasil untuk slot '{slot_name}'.")
            break
        except Exception as e:
            log.warning(f"Gemini gagal [{model_name}]: {e}")
            continue

    if not output_data or "penjelasan" not in output_data or "image_prompt" not in output_data:
        log.warning("Semua percobaan Gemini gagal. Menggunakan fallback teks.")
        return fallback_text, fallback_image_prompt

    penjelasan = output_data["penjelasan"]
    image_prompt = output_data["image_prompt"]

    if isinstance(penjelasan, list):
        penjelasan = " ".join(penjelasan)
    if isinstance(image_prompt, list):
        image_prompt = " ".join(image_prompt)

    # Guardrail FR-14
    forbidden_words = ["obat", "insulin", "dosis", "sembuh", "menyembuhkan", "resep dokter"]
    if any(word in penjelasan.lower() for word in forbidden_words):
        log.warning(f"Output Gemini ditolak guardrail: {penjelasan[:100]}")
        return fallback_text, fallback_image_prompt

    return penjelasan, image_prompt
