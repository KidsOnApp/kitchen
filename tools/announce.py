"""
Spoken dawn and sunset announcements for the kitchen page, in the style of a quiet radio station.

Runs every night on GitHub Actions and writes:
  audio/alba.mp3, audio/tramonto.mp3   today's announcements (Italian neural voice, edge-tts)
  audio/announce.json                  date, times and the texts that were spoken
The page plays them, after a soft chime, at sunrise and sunset.
"""
import asyncio, datetime as dt, json, os, random, urllib.parse, urllib.request

LAT, LON, TZ, PLACE = 45.10, 7.83, "Europe/Rome", "Pavarolo"
VOICE = "it-IT-IsabellaNeural"     # calm female voice; alternative: it-IT-ElsaNeural, it-IT-DiegoNeural
RATE, PITCH = "-12%", "-2Hz"         # a little slower and lower: softer
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "audio")

NUM = ["zero", "una", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci",
       "undici", "dodici", "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto",
       "diciannove", "venti"]
TENS = {20: "venti", 30: "trenta", 40: "quaranta", 50: "cinquanta"}


def words(n):
    """0-59 in Italian words (for minutes and degrees)."""
    if n < 21:
        return "uno" if n == 1 else NUM[n]
    t, u = divmod(n, 10)
    base = TENS[t * 10]
    if u in (1, 8):
        base = base[:-1]
    return base + ("" if u == 0 else ("tré" if u == 3 else ("uno" if u == 1 else NUM[u])))


def time_words(h, m):
    hours = "l'una" if h == 1 else f"le {NUM[h] if h <= 20 else 'venti' + ('uno' if h == 21 else NUM[h - 20])}"
    hours = hours.replace("le ventiuno", "le ventuno")
    return hours if m == 0 else f"{hours} e {words(m)}"


def deg_words(t):
    t = round(t)
    if t == 0:
        return "zero gradi"
    if abs(t) == 1:
        return ("meno " if t < 0 else "") + "un grado"
    return ("meno " if t < 0 else "") + words(abs(t)) + " gradi"


SKY = {0: "cielo sereno", 1: "cielo quasi sereno", 2: "qualche nuvola", 3: "cielo coperto",
       45: "nebbia", 48: "nebbia", 51: "pioviggine", 53: "pioviggine", 55: "pioviggine",
       61: "pioggia leggera", 63: "pioggia", 65: "pioggia forte", 71: "qualche fiocco di neve",
       73: "neve", 75: "neve abbondante", 80: "qualche rovescio", 81: "rovesci", 82: "rovesci forti",
       95: "temporali", 96: "temporali", 99: "temporali"}

url = ("https://api.open-meteo.com/v1/forecast"
       f"?latitude={LAT}&longitude={LON}&timezone={urllib.parse.quote(TZ)}"
       "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset&forecast_days=2")
d = json.loads(urllib.request.urlopen(url, timeout=30).read())["daily"]
rise = dt.datetime.fromisoformat(d["sunrise"][0])
sett = dt.datetime.fromisoformat(d["sunset"][0])
sky_today = SKY.get(d["weather_code"][0], "tempo variabile")
sky_tomorrow = SKY.get(d["weather_code"][1], "tempo variabile")
tmax, tmin_tomorrow = d["temperature_2m_max"][0], d["temperature_2m_min"][1]
rnd = random.Random(d["sunrise"][0])          # same choice for the whole day

alba = rnd.choice([
    f"Sono {time_words(rise.hour, rise.minute)}. Su {PLACE} sorge il sole. "
    f"Oggi {sky_today}, massima di {deg_words(tmax)}. Buona giornata.",
    f"Buongiorno. Sono {time_words(rise.hour, rise.minute)}, e a {PLACE} è l'alba. "
    f"Per oggi {sky_today}, fino a {deg_words(tmax)}.",
    f"{time_words(rise.hour, rise.minute).capitalize()}. Il sole si alza sulla collina. "
    f"La giornata porta {sky_today}, con una massima di {deg_words(tmax)}. Buongiorno.",
])
tramonto = rnd.choice([
    f"Sono {time_words(sett.hour, sett.minute)}. Su {PLACE} tramonta il sole. "
    f"Per domani {sky_tomorrow}. Buona serata.",
    f"{time_words(sett.hour, sett.minute).capitalize()}. Il sole è appena tramontato. "
    f"Stanotte minima di {deg_words(tmin_tomorrow)}, domani {sky_tomorrow}. Buona sera.",
    f"Sono {time_words(sett.hour, sett.minute)}, la luce del giorno se ne va. "
    f"Domani a {PLACE} {sky_tomorrow}. Buona serata.",
])


async def speak(text, path):
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH).save(path)


os.makedirs(OUT, exist_ok=True)
asyncio.run(speak(alba, os.path.join(OUT, "alba.mp3")))
asyncio.run(speak(tramonto, os.path.join(OUT, "tramonto.mp3")))
json.dump({"date": d["sunrise"][0][:10], "sunrise": d["sunrise"][0], "sunset": d["sunset"][0],
           "alba": alba, "tramonto": tramonto},
          open(os.path.join(OUT, "announce.json"), "w"), ensure_ascii=False, indent=1)
print(alba)
print(tramonto)
