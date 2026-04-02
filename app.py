"""
Edge TTS Server - API HTTP para generar audio con voces de Microsoft Edge
Deploy gratis en Render.com, Railway, o Replit
"""
import asyncio
import edge_tts
import io
import os
import tempfile
from flask import Flask, request, send_file, jsonify

app = Flask(__name__)

# Voces en español argentino disponibles
VOCES_DISPONIBLES = {
    "elena": "es-AR-ElenaNeural",      # Femenina argentina
    "tomas": "es-AR-TomasNeural",       # Masculino argentino
    "elena_mx": "es-MX-DaliaNeural",   # Femenina mexicana
    "jorge_mx": "es-MX-JorgeNeural",   # Masculino mexicano
    "elvira_es": "es-ES-ElviraNeural",  # Femenina española
    "alvaro_es": "es-ES-AlvaroNeural",  # Masculino español
}

@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "Edge TTS Server",
        "voces_disponibles": VOCES_DISPONIBLES
    })

@app.route("/tts", methods=["POST"])
def text_to_speech():
    """
    Genera audio MP3 desde texto.

    Body JSON:
    {
        "text": "Texto a convertir en audio",
        "voice": "elena",  // opcional, default: elena
        "rate": "+0%",      // opcional, velocidad (-50% a +100%)
        "volume": "+0%",    // opcional, volumen
        "pitch": "+0Hz"     // opcional, tono
    }
    """
    data = request.get_json()

    if not data or "text" not in data:
        return jsonify({"error": "Se requiere el campo 'text'"}), 400

    text = data["text"]
    voice_key = data.get("voice", "elena")
    rate = data.get("rate", "+0%")
    volume = data.get("volume", "+0%")
    pitch = data.get("pitch", "+0Hz")

    # Resolver nombre de voz
    voice = VOCES_DISPONIBLES.get(voice_key, voice_key)
    if voice_key not in VOCES_DISPONIBLES and not voice_key.startswith("es-"):
        voice = VOCES_DISPONIBLES["elena"]

    try:
        audio_data = asyncio.run(generate_audio(text, voice, rate, volume, pitch))
        return send_file(
            io.BytesIO(audio_data),
            mimetype="audio/mpeg",
            as_attachment=True,
            download_name="audio.mp3"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/tts/base64", methods=["POST"])
def text_to_speech_base64():
    """
    Igual que /tts pero devuelve el audio en base64 (útil para Make.com)
    """
    import base64

    data = request.get_json()

    if not data or "text" not in data:
        return jsonify({"error": "Se requiere el campo 'text'"}), 400

    text = data["text"]
    voice_key = data.get("voice", "elena")
    rate = data.get("rate", "+0%")
    volume = data.get("volume", "+0%")
    pitch = data.get("pitch", "+0Hz")

    voice = VOCES_DISPONIBLES.get(voice_key, voice_key)
    if voice_key not in VOCES_DISPONIBLES and not voice_key.startswith("es-"):
        voice = VOCES_DISPONIBLES["elena"]

    try:
        audio_data = asyncio.run(generate_audio(text, voice, rate, volume, pitch))
        audio_b64 = base64.b64encode(audio_data).decode("utf-8")
        return jsonify({
            "success": True,
            "audio_base64": audio_b64,
            "format": "mp3",
            "voice": voice,
            "text_length": len(text)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/voices", methods=["GET"])
def list_voices():
    """Lista todas las voces disponibles en español"""
    voices = asyncio.run(get_spanish_voices())
    return jsonify({"voices": voices})

async def generate_audio(text, voice, rate, volume, pitch):
    """Genera audio usando Edge TTS"""
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        volume=volume,
        pitch=pitch
    )

    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]

    return audio_bytes

async def get_spanish_voices():
    """Obtiene todas las voces en español disponibles"""
    voices = await edge_tts.list_voices()
    spanish_voices = [
        {
            "name": v["ShortName"],
            "gender": v["Gender"],
            "locale": v["Locale"],
            "friendly_name": v["FriendlyName"]
        }
        for v in voices
        if v["Locale"].startswith("es-")
    ]
    return spanish_voices

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
