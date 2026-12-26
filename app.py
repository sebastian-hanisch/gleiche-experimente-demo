"""Gleiche Experimente, andere Ursache - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zwei Welten desselben Tages, mit und ohne Maschinenausfall. Jede Welt für sich ist exakt dieselbe, egal wie man beide verbindet; der
Anteil der Verspätungen, den der Ausfall verursacht hat, hängt trotzdem an dieser Verbindung.

Lauffähig mit: streamlit run app.py
"""

import pandas as pd
import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import gex_constants as C
import gex_day as G
import gex_evaluation as ev
import gex_pdf_export as PDF
from gex_layout import dunkles_design, kopf_css
from gex_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
import gex_visualization as V

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gleiche Experimente – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _per_job(D):
    return ev.per_job(D)


@st.cache_data(show_spinner=False)
def _day_statistics(D):
    return ev.day_statistics(D)


def verdict(pair):
    kind, text = pair
    getattr(st, kind)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in gex_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🔀 Gleiche Experimente, andere Ursache")
st.markdown(
    f"""
Eine Maschine fällt aus, danach sind Aufträge zu spät: **Welchen Anteil davon hat der Ausfall verursacht?** Eine Simulation, die die
Welt mit und die Welt ohne Ausfall jede für sich richtig nachbildet, legt mit ihrer **Kopplung** zusätzlich fest, wie derselbe Tag in
beiden Welten zusammenhängt. Leitfrage der Reihe: **{C.LEITFRAGE}** Hier lassen die Daten einen Bereich offen, und der angesetzte
Mechanismus wählt darin.

Das Modell ist **ausgedacht**; keine Zahl ist eine Haftungs-, Rechts- oder Betriebsaussage. Unten folgen **🔬 vier Experimente**,
**🚧 Wo die Annahmen enden** und die **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gleiche-versuche-andere-ursache-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Maschine steht kurz still, und später sind Aufträge zu spät. Wie viele davon wären ohne den Stillstand pünktlich gewesen? Dafür muss man denselben Tag zweimal nachspielen, mit und ohne Stillstand. Jeder der beiden nachgespielten Tage kann für sich völlig gewöhnlich aussehen, und trotzdem hängt die Antwort davon ab, was beide gemeinsam haben sollen: die Dauer je Auftrag, den Zufall je Uhrzeit oder gar nichts. Aus Notizen, in denen je Tag nur eine der beiden Varianten stattfindet (per Los bestimmt) und nur Ankunft, Beginn und Ende jedes Auftrags stehen, lässt sich das nicht ablesen. Diese Demo zeigt, wie weit die Antworten auseinanderliegen. Das Modell ist ausgedacht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/gleiche-versuche-andere-ursache-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Gegenwelt", expanded=True):
    answers = ev.two_job_day_answers((3, 3))
    table = ev.two_job_table()
    p0_two = sum(r["late0"] for r in table) / len(table)
    p1_two = sum(r["late1"] for r in table) / len(table)
    st.markdown(
        f"""
**Zwei Aufträge.** Jede Bearbeitung dauert 1 oder 3 Zeiteinheiten, je mit Wahrscheinlichkeit ½. Auftrag 2 kommt 2 Zeiteinheiten
nach Auftrag 1. Zu spät ist, wer länger als 3 Zeiteinheiten im System ist. Im Ausfall steht die Maschine 1 Zeiteinheit, unmittelbar
bevor Auftrag 2 beginnen kann. Auftrag 1 ist nie zu spät.
"""
    )
    st.dataframe(
        pd.DataFrame(
            [{"Dauer Auftrag 1": r["d1"], "Dauer Auftrag 2": r["d2"],
              "Durchlaufzeit Auftrag 2 ohne Ausfall": f"{r['flow0']}{' (zu spät)' if r['late0'] else ''}",
              "mit Ausfall": f"{r['flow1']}{' (zu spät)' if r['late1'] else ''}"} for r in table]
        ),
        hide_index=True, width="stretch",
    )
    st.markdown(
        f"""
Jede Zeile hat Wahrscheinlichkeit ¼. Zu spät ist Auftrag 2 ohne Ausfall in {ev.pct(p0_two, 0)} und mit Ausfall in {ev.pct(p1_two, 0)}
der Fälle. Jetzt wird ein Tag **mit** Ausfall beobachtet, beide Aufträge dauern 3, Auftrag 2 ist zu spät.
**Wäre er ohne Ausfall pünktlich gewesen?** Drei Gegenwelten antworten:

* **am Auftrag** (jeder Auftrag behält seine Dauer): {"ja" if answers["job"] else "**nein**"}, denn auch ohne Ausfall wäre er zu spät.
* **an der Uhrzeit** (wer zur Zeit t beginnt, bekommt die Zahl von t): mit {ev.pct(answers["clock"], 0)} **ja**. Ohne Ausfall begänne
  Auftrag 2 früher, zu einem Zeitpunkt, dessen Zahl nie beobachtet wurde.
* **neuer Seed** (die Welt ohne Ausfall zieht alle Dauern neu): mit {ev.pct(answers["new"], 0)} **ja**.

Alle drei geben jeder Welt für sich dieselbe Verteilung aller Ankünfte, Starts und Fertigstellungen.
"""
    )

st.caption("🔗 Die Adresszeile spiegelt die Einstellungen der Seitenleiste – einfach kopieren, um sie zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    n = st.slider("Aufträge in der Schicht", *bounds("n_slider"), step=C.N_STEP, key="n_slider",
                  help="Auftrag i kommt 2 Zeiteinheiten nach Auftrag i − 1 an. Frist, Dauerverteilung und Ausfallort sind fest.")
    D = st.slider("Ausfalldauer D", *bounds("d_slider"), key="d_slider",
                  help="Zeiteinheiten Stillstand, unmittelbar bevor Auftrag 3 beginnen kann. D = 0: Der Ausfall tut nichts.")
    seed = st.number_input("Zufalls-Seed (zieht den gezeigten Tag)", *bounds("seed_input"), key="seed_input", step=1,
                           help="Bestimmt nur den Tag oben und den Strom in Experiment 4. Die Anteile der Kernfragen hängen nicht daran.")
    st.button("🎲 Neuen Tag ziehen", width="stretch", on_click=randomize_seed)

sync_query_params({"n_slider": int(n), "d_slider": int(D), "seed_input": int(seed)})

settings = ev.Settings(int(n), int(D), int(seed))
with st.spinner("Rechne die Gegenwelten (bis 40 Aufträge) ..."):
    per_job = _per_job(settings.D)
shares = ev.shares(per_job, settings.n)
curve = ev.curve(per_job)
day = ev.day(settings)

# --- Primäransicht: ein beobachteter Tag -------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ein beobachteter Tag mit Ausfall")
m1, m2, m3 = st.columns(3)
m1.metric("Zu spät an diesem Tag (mit Ausfall)", f"{len(day.rows)} von {settings.n}")
m2.metric("Davon auch ohne Ausfall zu spät (am Auftrag)", f"{sum(1 - r.on_time_job for r in day.rows)}")
m3.metric("„Das Gegenteil überwiegt“ (Uhrzeit gegen Auftrag)", f"{ev.day_counts(day.rows)['gegenteil']}")
st.plotly_chart(V.build_timeline(day.observed, day.same_job, day.clock, settings.D, ev.MODEL.outage_job), width="stretch",
                key="timeline_chart")
st.caption(
    "Obere Zeile: der beobachtete Tag. Mitte: derselbe Tag ohne Ausfall, jeder Auftrag mit derselben Dauer. Unten: ohne Ausfall an der "
    "Uhrzeit. Dort ist die Dauer nur bekannt, wenn der Startzeitpunkt auch oben benutzt wurde; schraffierte Balken zeigen **einen** "
    "möglichen Wert, die Tabelle rechnet mit allen."
)
if day.rows:
    st.markdown("**Je verspätetem Auftrag: Wäre er ohne Ausfall pünktlich gewesen?**")
    st.dataframe(
        pd.DataFrame(PDF.table_rows(day.rows),
                     columns=["Auftrag", "am Auftrag", "an der Uhrzeit (ja)", "neuer Seed (ja)", "Urteil Auftrag gegen Uhrzeit"]),
        hide_index=True, width="stretch",
    )
verdict(ev.verdict_day(settings.D, day.rows))
st.download_button(
    "📄 Bericht als PDF herunterladen",
    data=PDF.report(settings, shares, day, ev.bridge_text(ev.bridge(per_job)) if ev.shows_bridge(settings) else None),
    file_name="gleiche-experimente-bericht.pdf", mime="application/pdf",
)

# --- Kernfragen ------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage 1: Was ist in jeder Gegenwelt gleich?")
k1, k2, k3 = st.columns(3)
k1.metric("Zu spät ohne Ausfall", ev.pct(shares.mean_p0))
k2.metric("Zu spät mit Ausfall", ev.pct(shares.mean_p1))
k3.metric("Netto durch den Ausfall", f"{ev.de(100 * shares.netto)} Punkte")
st.caption(f"Anteil aller Aufträge, Mittel über die {settings.n} Aufträge der Schicht, D = {settings.D}, Frist 3.")
verdict(ev.verdict_same(shares))

st.markdown("## ❓ Kernfrage 2: Wie viel verursacht der Ausfall?")
st.caption(
    f"**Anteil durch den Ausfall** ({settings.n} Aufträge, D = {settings.D}, Frist 3): unter den mit Ausfall verspäteten Aufträgen der "
    "Anteil, der ohne ihn pünktlich gewesen wäre. Gezählt wird jeder verspätete Auftrag, also jedes Paar (Tag, verspäteter Auftrag), "
    "nach Wahrscheinlichkeit gewichtet."
)
q1, q2, q3 = st.columns(3)
q1.metric("am Auftrag", ev.pct(shares.job))
q2.metric("an der Uhrzeit", ev.pct(shares.clock))
q3.metric("neuer Seed", ev.pct(shares.new))
verdict(ev.verdict_core(shares))
st.markdown(
    "Für einen festen Auftrag ist das die **PN** (Wahrscheinlichkeit, dass der Ausfall notwendig war) aus dem ersten Stück der Reihe. "
    "Der Anteil durch den Ausfall fasst diese PN je Auftrag mit dem Gewicht p1 (Anteil der Tage, an denen der Auftrag mit Ausfall zu "
    "spät ist) zusammen: Er ist PN für ein nach Wahrscheinlichkeit gezogenes Paar (Tag, verspäteter Auftrag)."
)
if ev.shows_bridge(settings):
    st.info(ev.bridge_text(ev.bridge(per_job)))

st.markdown("---")

# --- Experiment 1 ----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Was lassen die Daten offen?")
st.caption(
    f"{settings.n} Aufträge. Graue Balken: der Bereich, in dem jede Kopplung mit denselben Verteilungen je Welt liegt (Schranken "
    "je Auftrag, summiert). Marken: die drei Gegenwelten. Umrandet: Ihr D."
)
with st.spinner("Rechne alle Ausfalldauern ..."):
    by_D = [ev.shares(_per_job(d), settings.n) for d in C.D_VALUES]
st.plotly_chart(V.build_bounds(by_D, settings.D), width="stretch", key="bounds_chart")
verdict(ev.verdict_bounds(shares))

st.markdown("---")

# --- Experiment 2 ----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Die lange Schicht")
st.caption(
    f"D = {settings.D}, Schichten mit 6 bis 40 Aufträgen; gestrichelt: Ihre Länge. Die Schicht startet leer und ist nicht "
    "eingeschwungen (im Mittel 1,9 Zeiteinheiten Arbeit je 2 Zeiteinheiten Ankunftsabstand); das ist Teil des Modells."
)
st.plotly_chart(V.build_curve(curve, settings.n), width="stretch", key="curve_chart")
st.plotly_chart(V.build_late_curve(curve, settings.n), width="stretch", key="late_chart")
st.caption("Unten: verspätete Aufträge als Anteil aller Aufträge, in jeder Gegenwelt gleich.")
verdict(ev.verdict_long(curve[0], shares))

st.markdown("---")

# --- Experiment 3 ----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Auftrag oder Uhrzeit")
st.caption(
    f"Dieses Experiment rechnet immer mit {C.DAY_STATS_N} Aufträgen (alle 6 561 Tage, exakt), auch wenn die Seitenleiste eine andere "
    f"Länge zeigt. D = {settings.D}. „Am Auftrag“ setzt an, dass die Dauer am Werkstück hängt und der Ausfall sie nicht ändert. "
    "„An der Uhrzeit“ setzt an, dass je Startzeitpunkt eine eigene, unabhängige Zahl die Dauer festlegt, in beiden Welten dieselbe."
)
with st.spinner("Zähle alle 6 561 Tage mit 8 Aufträgen auf (rund eine Sekunde) ..."):
    stats = _day_statistics(settings.D)
e1, e2 = st.columns(2)
e1.metric("am Auftrag, im Mittel", ev.pct(stats.share_job, 2))
e2.metric("an der Uhrzeit, im Mittel", ev.pct(stats.share_clock, 2))
if stats.share_job is not None:
    st.plotly_chart(V.build_histogram(stats), width="stretch", key="hist_chart")
    st.dataframe(
        pd.DataFrame(
            [
                ("Uhrzeit lässt offen (Antwort weder 0 noch 100 %)", ev.pct(stats.open_share, 2)),
                ("Uhrzeit und Antwort am Auftrag mehr als 0,1 auseinander", ev.pct(stats.far_share, 2)),
                ("das Gegenteil überwiegt (Abstand über 0,5)", ev.pct(stats.opposite_share, 2)),
                ("Tage mit mindestens einem solchen Auftrag (unter den Tagen mit Verspätung)", ev.pct(stats.days_opposite, 2)),
            ],
            columns=["Zählung (Einheit: Paare aus Tag und verspätetem Auftrag, letzte Zeile: Tage)", "Anteil"],
        ),
        hide_index=True, width="stretch",
    )
verdict(ev.verdict_clock(stats))
st.markdown("Beide Mechanismen geben jeder Welt dieselbe Verteilung der Protokolle.")

st.markdown("---")

# --- Experiment 4 ----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Gleicher Zufalls-Seed, andere Welt")
st.caption(
    "Beide Welten lesen denselben Zufallsstrom (gleicher Zufalls-Seed). Beim **verschobenen Strom** zieht der Ausfallbaustein vor "
    "Auftrag 3 eine Zahl, auch wenn er daraus 0 Zeiteinheiten macht."
)
build = st.radio("Bauart der Simulation", C.BUILDS, key="build_radio")
null_test = st.toggle("Nullprobe: dieses Experiment mit D = 0 rechnen", key="null_toggle")
shifted = build == C.BUILD_SHIFTED
d_four = 0 if null_test else settings.D
pj_four = _per_job(d_four)
s_four = ev.shares(pj_four, settings.n)
share_here = s_four.shifted if shifted else s_four.job
f1, f2 = st.columns(2)
f1.metric(f"Anteil durch den Ausfall, gewählte Bauart (D = {d_four})", ev.pct(share_here, 2))
f2.metric("zum Vergleich: jede Ziehung gebunden", ev.pct(s_four.job, 2))
rows4 = G.draw_table(ev.MODEL, settings.seed, settings.n, d_four, shifted)
st.markdown(f"**Ein Tag aus dem Strom zum Zufalls-Seed {settings.seed}: Welche Ziehung bekommt welcher Auftrag?**")
st.dataframe(
    pd.DataFrame(
        [
            {"Auftrag": r.job, "ohne Ausfall: Ziehung Nr.": r.draw0, "ohne: Dauer": r.value0, "ohne: zu spät": "ja" if r.late0 else "nein",
             "mit Ausfall: Ziehung Nr.": r.draw1, "mit: Dauer": r.value1, "mit: zu spät": "ja" if r.late1 else "nein",
             "dieselbe Ziehung": "ja" if r.draw0 == r.draw1 else "nein"}
            for r in rows4
        ]
    ),
    hide_index=True, width="stretch", height=min(420, 38 + 35 * settings.n),
)
verdict(ev.verdict_stream(shifted, d_four, settings.n, share_here, s_four.job))

st.markdown("---")

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Eine Maschine, Reihenfolge nach Ankunft** | Gegenprobe über alle Tage mit 8 Aufträgen: Bei kürzester Dauer zuerst, letzter Ankunft zuerst oder zwei Maschinen mit eigener Schlange (der Auftrag geht zur kürzeren) wird mancher Auftrag **mit** Ausfall früher fertig; dann ist „am Auftrag“ nicht gesichert die untere Grenze. Kürzeste Dauer zuerst, D = 2: am Auftrag 79,0 %, eine andere Kopplung mit denselben Verteilungen je Welt kommt auf 70,1 %. Bei zwei oder drei gleichen Maschinen mit gemeinsamer Schlange bleibt „am Auftrag“ die untere Grenze. | – |
| **Der Ausfall ist reiner Stillstand** | Ändert er auch die Dauerverteilung (etwa durch Verschleiß), legt „dasselbe Werkstück“ allein keine Kopplung fest; jede Regel dafür (etwa Gumbel-max) wäre eine weitere Annahme. Nicht gemessen. | – |
| **Ein Versuch zeigt je Tag eine der beiden Welten** | Dann unterscheidet er diese Mechanismen nicht, wenn die Wahl der Welt unabhängig von den Zufallszahlen des Tages ist (etwa per Los) und er nur Ankünfte, Starts und Fertigstellungen aufzeichnet, auch mit beliebig vielen unabhängigen Tagen. Wer vorab messen kann, was die Dauer festlegt, dieselbe Einheit unter beiden Bedingungen fahren kann, ohne dass der erste Lauf den zweiten ändert, oder Größen außerhalb dieser Aufzeichnung misst, hat andere Daten. Ob das reicht, ist hier nicht gemessen. | – |
| **Die Kopplung ist bekannt** | Welche Verbindung man ansetzt, muss mit Wissen über den Ablauf begründet werden. Dass solches Wissen sie festlegt oder dass genau eine zutrifft, ist nicht gezeigt. „An der Uhrzeit“ lässt selbst nach dem beobachteten Tag den Kontext offen. | das dritte Stück der Reihe setzt Mechanismus und Kontext als bekannt voraus |
| **Eine einzige Ursache** | Mit mehreren Ursachen kommt die Frage hinzu, wie man teilt. | das dritte Stück der Reihe |

Gemeinsame Zufallszahlen dienen anderswo einem anderen Zweck: In der Demo [Gekoppelte Ziehungen](https://sebastianhanisch-gekoppelte-ziehungen-demo.streamlit.app/)
ist die gesuchte mittlere Differenz bei jeder Kopplung dieselbe, und die Kopplung ändert die Streuung der Schätzung. Hier hängt die gesuchte Größe selbst an der Kopplung.
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gleiche-versuche-andere-ursache-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Maschine mit Aufträgen in Ankunftsreihenfolge, die Verteilung der Dauern, eine Frist und ein Stillstand der Dauer $D$. Gesucht ist, welchen Anteil der mit Ausfall verspäteten Aufträge der Ausfall verursacht hat, je nach Kopplung der Welten mit und ohne Ausfall.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Aufträge in der Schicht |
| $d_i$ | Bearbeitungsdauer von Auftrag $i$ |
| $D$ | Länge des Stillstands vor Auftrag 3 |
| $p_{0j}$, $p_{1j}$ | Wahrscheinlichkeit, dass Auftrag $j$ ohne bzw. mit Ausfall zu spät ist |
| $h_j$ | Wahrscheinlichkeit, dass Auftrag $j$ mit Ausfall zu spät und ohne ihn pünktlich ist |
| $S$ | Anteil durch den Ausfall |
| $q$ | Wahrscheinlichkeit an einem beobachteten Tag, dass der Auftrag ohne Ausfall pünktlich wäre (Kopplung an der Uhrzeit) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/gleiche-versuche-andere-ursache-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Verteilung der Dauern, der Ankunftsabstand 2, die Frist 3 und ein Stillstand der Dauer $D$ vor
Auftrag 3. Gesucht ist, welchen Anteil der mit Ausfall verspäteten Aufträge der Ausfall verursacht hat. **Kopplung** heißt hier die
gemeinsame Verteilung der beiden Welten desselben Tages bei festen Verteilungen je Welt (anderswo heißt Kopplung auch: gemeinsame
Zufallszahlen zur Varianzsenkung, die Treffzeit zweier Ketten oder ein Transportplan).

| Symbol | Bedeutung |
|---|---|
| $a_i = 2(i-1)$ | Ankunftszeit von Auftrag $i$ |
| $d_i$ | Dauer von Auftrag $i$: 1, 2 oder 3 mit 0,3, 0,5 und 0,2, innerhalb jeder Welt von Auftrag zu Auftrag unabhängig |
| $e_i$ | Stillstand unmittelbar vor Auftrag $i$: mit Ausfall $D$ für $i = 3$, sonst 0 |
| $C_i$, $F_i$ | Fertigstellung und Durchlaufzeit $C_i - a_i$ |
| $Y_j^0$, $Y_j^1$ | Auftrag $j$ ist ohne bzw. mit Ausfall zu spät |
| $p_{0j}$, $p_{1j}$ | Wahrscheinlichkeit dafür |
| $h_j$ | $P(Y_j^1 = 1, Y_j^0 = 0)$: durch den Ausfall zu spät (harmed je Auftrag) |
| $g_j$ | $P(Y_j^0 = 1, Y_j^1 = 0)$: durch den Ausfall doch pünktlich (helped) |
| $S$ | Anteil durch den Ausfall |
| $q$ | Antwort an der Uhrzeit an einem beobachteten Tag |

**Eine Welt.**

$$C_i = \max(C_{i-1}, a_i) + e_i + d_i, \qquad F_i = C_i - a_i, \qquad Y_i = \mathbf{1}[F_i > 3]$$

$$F_i = \max(F_{i-1} - 2,\ 0) + e_i + d_i, \qquad F_0 = 0$$

Aus dieser Rekursion folgen $p_{0j}$ und $p_{1j}$ durch Vorwärtsrechnen der Verteilung von $F_i$.

**Vier Kopplungen.** *Am Auftrag:* Auftrag $i$ hat in beiden Welten dieselbe Dauer. *An der Uhrzeit:* je Zeitpunkt $t$ eine
unabhängige Zahl; wer in einer Welt zur Zeit $t$ beginnt, bekommt sie. *Neuer Seed:* die Welt ohne Ausfall zieht alle Dauern neu.
*Verschobener Strom* (Experiment 4): ein Strom $u_1, u_2, \dots$; ohne Ausfall bekommt Auftrag $i$ die Zahl $u_i$, mit
Ausfallbaustein bekommt er $u_i$ für $i < 3$ und $u_{i+1}$ für $i \ge 3$.
In jeder dieser Kopplungen bekommt jeder Start eine Zahl, die diese Welt noch nicht benutzt hat, unabhängig vom bisherigen Verlauf und
mit derselben Verteilung. Deshalb hat jede Welt für sich dieselbe Verteilung aller Ankünfte, Starts und Fertigstellungen.

**Anteil durch den Ausfall** einer Schicht mit $n$ Aufträgen:

$$S = \frac{\sum_{j \le n} h_j}{\sum_{j \le n} p_{1j}}$$

Mit $\mathrm{PN}_j = h_j / p_{1j}$ (für $p_{1j} > 0$) ist das eine gewichtete PN:

$$S = \frac{\sum_{j} p_{1j}\,\mathrm{PN}_j}{\sum_{j} p_{1j}}$$

**Netto hängt nicht an der Kopplung:**

$$h_j - g_j = p_{1j} - p_{0j}$$

**Am Auftrag ist die untere Grenze (Beweis).** $C_i$ fällt in keinem $e_k$, weil Maximum und Summe nicht fallen (Induktion über $i$).
Mit denselben Dauern ist mit Ausfall also kein Auftrag früher fertig: $g_j = 0$ und $h_j = p_{1j} - p_{0j}$. In jeder Kopplung ist
$h_j \ge p_{1j} - p_{0j}$. Damit:

$$S_{\text{am Auftrag}} = 1 - \frac{\sum_j p_{0j}}{\sum_j p_{1j}}$$

$$S_{\text{neuer Seed}} = 1 - \frac{\sum_j p_{0j}\, p_{1j}}{\sum_j p_{1j}}$$

**Schranken über alle Kopplungen** je Auftrag (Fréchet):

$$\max(0,\ p_{1j} - p_{0j}) \;\le\; h_j \;\le\; \min(p_{1j},\ 1 - p_{0j})$$

Die untere Summe erreicht „am Auftrag“. Die obere Summe ist je Auftrag gebildet. Sie ist 100 % genau dann, wenn
$p_{0j} + p_{1j} \le 1$ für jeden Auftrag gilt; das ist nötig, aber nicht hinreichend dafür, dass eine Kopplung 100 % für alle
Aufträge zugleich erreicht. In diesem Modell (6 bis 40 Aufträge, gerade) ist die Summe 100 % bei $D \le 2$ und kleiner bei $D = 3, 4$;
dass eine Kopplung die obere Summe für alle Aufträge zugleich erreicht, ist für 6 bis 14 Aufträge in den Tests berechnet, darüber
nicht gezeigt.

**Ein einzelner Tag.** Beobachtet sind die Dauern der Welt mit Ausfall und damit ihre Startzeitpunkte. Am Auftrag ist die Antwort
0 oder 1. An der Uhrzeit ist

$$q = P(F_j^0 \le 3 \mid \text{beobachteter Tag mit Ausfall})$$

Beginnt die Welt ohne Ausfall zu einem beobachteten Zeitpunkt, ist die Dauer bekannt. Ein nie benutzter Zeitpunkt behält seine
ursprüngliche Verteilung, weil sein Wert nicht beeinflusst, welche Zeitpunkte die beobachtete Welt benutzt hat.

**Rechenweg „an der Uhrzeit“.** Die Zustände (nächster Auftrag und seine Startzeit in beiden Welten) werden in der Reihenfolge der Zeit
abgearbeitet, jeder Zeitpunkt wird einmal gezogen. Steht Auftrag $j$ in einer Welt fest, braucht die andere für ihn nur noch ungelesene
Zahlen; ihre Wahrscheinlichkeit ist dann die einer Welt allein. Alle Anteile der Seite sind exakt gerechnet (Gleitkomma), ohne
Simulation.

**Vorarbeit.** Die Verbindung gemeinsamer Zufallszahlen mit Kausalfragen ist veröffentlicht: Buffalo, Pearson und Klein beschreiben,
dass zustandsbehaftete Zufallsgeneratoren die Zuordnung zerstören können, wenn ein Eingriff den Ablauf ändert
([Preprint 2026](https://arxiv.org/abs/2603.11084), Kurzfassung gelesen); Klein u. a. richten Zufallszahlen zwischen Szenarien aus
([Preprint 2024](https://arxiv.org/abs/2409.02086), Kurzfassung gelesen). Dawid und Musio nennen eine Willkür kontrafaktischer
Ansätze, die sich durch zusätzliche Struktur verringern, im Allgemeinen aber nicht beseitigen lässt
([Effects of Causes and Causes of Effects](https://arxiv.org/abs/2104.00119), Kurzfassung gelesen). Die Seite beansprucht keine Neuheit.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Ursachenzuschreibung: Ausfall bis Extremjahr](https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html)."
)
