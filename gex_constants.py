"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

N_MIN, N_MAX, N_STEP, DEFAULT_N = 6, 40, 2, 8
D_MIN, D_MAX, DEFAULT_D = 0, 4, 2
SEED_MAX = 999999
DEFAULT_SEED = 1                 # kleinster Zufalls-Seed, dessen Tag (n = 8, D = 2) „am Auftrag“ beide Antworten zeigt
SEED_TWO_VERDICTS = 540          # kleinster Zufalls-Seed mit dem Tag 2,2,2,2,2,2,3,3 (n = 8)
SEED_BRIDGE = 0                  # kleinster Zufalls-Seed, dessen Tag (n = 6, D = 2) Auftrag 6 mit Ausfall zu spät lässt

N_VALUES = tuple(range(N_MIN, N_MAX + 1, N_STEP))
D_VALUES = tuple(range(D_MIN, D_MAX + 1))
DAY_STATS_N = 8                  # Experiment 3 zählt immer alle Tage dieser Länge auf
JOINT_UPPER_MAX_N = 14           # bis hierhin erreicht eine Kopplung die obere Schranke für alle Aufträge zugleich (Max-Fluss im Test)

LEITFRAGE = "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?"

COLOR_JOB = "#2F6B65"
COLOR_CLOCK = "#4c78a8"
COLOR_NEW = "#C46A1B"
COLOR_BOUNDS = "rgba(120,120,120,0.25)"
COLOR_ONTIME = "#7BAF9A"
COLOR_LATE = "#C8553D"
COLOR_OUTAGE = "#8a8a8a"

PRESETS = {
    "Eine Schicht, Ausfall 2": {"n": DEFAULT_N, "d": 2, "seed": DEFAULT_SEED},
    "Ausfall ohne Wirkung": {"n": DEFAULT_N, "d": 0, "seed": DEFAULT_SEED},
    "Lange Schicht": {"n": 40, "d": 2, "seed": DEFAULT_SEED},
    "Kurzer Ausfall": {"n": DEFAULT_N, "d": 1, "seed": DEFAULT_SEED},
    "Langer Ausfall: wenig Unterschied": {"n": DEFAULT_N, "d": 4, "seed": DEFAULT_SEED},
    "Ein Tag, zwei Urteile": {"n": 8, "d": 2, "seed": SEED_TWO_VERDICTS},
    "Ruhiger Tag aus Stück 1": {"n": 6, "d": 2, "seed": SEED_BRIDGE},
}
PRESET_HELP = {
    "Eine Schicht, Ausfall 2": "8 Aufträge, Ausfall der Dauer 2: Anteil durch den Ausfall je nach Gegenwelt 75,7, 76,4 oder 85,5 %.",
    "Ausfall ohne Wirkung": "D = 0: Der Ausfall tut nichts. Zwei Gegenwelten melden 0, der neue Seed 84,1 % der Verspäteten.",
    "Lange Schicht": "40 Aufträge, D = 2: 36,0 % (am Auftrag), 37,0 % (an der Uhrzeit), 70,8 % (neuer Seed).",
    "Kurzer Ausfall": "D = 1: 56,2, 62,4 und 85,1 %. Hier liegen am Auftrag und an der Uhrzeit im Mittel am weitesten auseinander (8 Aufträge).",
    "Langer Ausfall: wenig Unterschied": "D = 4: 83,6, 83,6 und 85,1 %. Selbst der neue Seed liegt nur 1,5 Punkte über dem Auftrag.",
    "Ein Tag, zwei Urteile": "Ein Tag, an dem Auftrag 8 am Auftrag „nein“ bekommt und an der Uhrzeit zu 92,4 % „ja“.",
    "Ruhiger Tag aus Stück 1": ("6 Aufträge, D = 2: mit der Zeile „Nur Auftrag 6“, der Frage aus dem ersten Stück der Reihe. „Ruhiger Tag“ "
                               "heißt dort der Tagestyp mit Ankunft alle 2 Zeiteinheiten; den gezeigten Einzeltag zieht hier der "
                               "Zufalls-Seed."),
}

BUILD_BOUND = "am Auftrag: jede Ziehung an die Auftragsnummer gebunden"
BUILD_SHIFTED = "verschobener Strom: der Ausfallbaustein zieht eine Zahl"
BUILDS = (BUILD_BOUND, BUILD_SHIFTED)
