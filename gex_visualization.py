"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import gex_constants as C
import gex_day as G

TRACK_OBSERVED = "mit Ausfall (beobachtet)"
TRACK_JOB = "ohne Ausfall, am Auftrag"
TRACK_CLOCK = "ohne Ausfall, an der Uhrzeit"
TRACKS = (TRACK_OBSERVED, TRACK_JOB, TRACK_CLOCK)


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=320, legend_y=-0.22):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=legend_y),
                      plot_bgcolor="rgba(0,0,0,0)", separators=",.")
    return lock_axes(fig)


def build_timeline(observed, same_job, clock_steps, D: int, outage_job: int):
    """Zeitleiste eines Tages in drei Zeilen. Farbe: pünktlich oder zu spät; schraffiert: Dauer nie beobachtet
    (an der Uhrzeit, ein möglicher Wert); grau: Stillstand."""
    fig = go.Figure()
    tracks = ((TRACK_OBSERVED, [(s, True) for s in observed]),
              (TRACK_JOB, [(s, True) for s in same_job]),
              (TRACK_CLOCK, [(c.step, c.observed) for c in clock_steps]))
    label_bars = len(observed) <= 16
    for late, color, name in ((False, C.COLOR_ONTIME, "pünktlich"), (True, C.COLOR_LATE, "zu spät")):
        for seen, hatch, suffix in ((True, "", ""), (False, "/", ", Dauer nie beobachtet (ein möglicher Wert)")):
            ys, bases, widths, texts, hover = [], [], [], [], []
            for track, steps in tracks:
                for step, known in steps:
                    if step.late != late or known != seen:
                        continue
                    ys.append(track)
                    bases.append(step.start)
                    widths.append(step.duration)
                    texts.append(str(step.job) if label_bars else "")
                    hover.append(f"Auftrag {step.job}: Ankunft {step.arrival}, Start {step.start}, Dauer {step.duration}, "
                                 f"Durchlaufzeit {step.flow}{'' if known else ' (Dauer nie beobachtet)'}")
            if not ys:
                continue
            fig.add_trace(go.Bar(
                y=ys, x=widths, base=bases, orientation="h", name=name + suffix, text=texts, textposition="inside",
                insidetextanchor="middle", hovertext=hover, hoverinfo="text",
                marker=dict(color=color, line=dict(color="rgba(0,0,0,0.55)", width=1),
                            pattern=dict(shape=hatch, fgcolor="rgba(0,0,0,0.55)", solidity=0.25)),
            ))
    if D and len(observed) >= outage_job:
        begin = observed[outage_job - 1].start - D
        fig.add_trace(go.Bar(y=[TRACK_OBSERVED], x=[D], base=[begin], orientation="h", name="Ausfall",
                             marker=dict(color=C.COLOR_OUTAGE), hovertext=[f"Ausfall: {D} Zeiteinheiten Stillstand ab {begin}"],
                             hoverinfo="text"))
    fig.update_layout(barmode="overlay")
    fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(TRACKS)), title_text="")
    fig.update_xaxes(title_text="Zeit (Zeiteinheiten)", rangemode="tozero")
    return _base(fig, height=300, legend_y=-0.35)


def build_bounds(rows, current_D: int):
    """Experiment 1: je Ausfalldauer der zulässige Bereich (Summe der Schranken je Auftrag) und die drei Anteile."""
    fig = go.Figure()
    xs = [f"D = {r.D}" for r in rows]
    fig.add_trace(go.Bar(
        x=xs, y=[100 * (r.hi - r.lo) for r in rows], base=[100 * r.lo for r in rows], name="Schranken je Auftrag, summiert",
        marker=dict(color=C.COLOR_BOUNDS, line=dict(color=["#222222" if r.D == current_D else "rgba(0,0,0,0)" for r in rows], width=2)),
        hovertext=[f"D = {r.D}: {100 * r.lo:.1f} bis {100 * r.hi:.1f} %".replace(".", ",") for r in rows], hoverinfo="text",
    ))
    for attr, name, color, symbol in (("job", "am Auftrag", C.COLOR_JOB, "circle"), ("clock", "an der Uhrzeit", C.COLOR_CLOCK, "x"),
                                      ("new", "neuer Seed", C.COLOR_NEW, "diamond")):
        fig.add_trace(go.Scatter(x=xs, y=[100 * getattr(r, attr) for r in rows], mode="markers", name=name,
                                 marker=dict(color=color, size=12, symbol=symbol),
                                 hovertemplate=name + ": %{y:.1f} %<extra></extra>"))
    fig.update_yaxes(title_text="Anteil an den Verspäteten (%)", range=[-3, 105])
    return _base(fig, height=340)


def build_curve(rows, current_n: int):
    """Experiment 2: die drei Anteile über die Schichtlänge."""
    xs = [r.n for r in rows]
    fig = go.Figure()
    for attr, name, color in (("job", "am Auftrag", C.COLOR_JOB), ("clock", "an der Uhrzeit", C.COLOR_CLOCK),
                              ("new", "neuer Seed", C.COLOR_NEW)):
        fig.add_trace(go.Scatter(x=xs, y=[100 * getattr(r, attr) for r in rows], mode="lines+markers", name=name,
                                 line=dict(color=color, width=2.5, dash="dot" if attr == "clock" else "solid"),
                                 hovertemplate=name + ", %{x} Aufträge: %{y:.1f} %<extra></extra>"))
    fig.add_vline(x=current_n, line=dict(color="#555555", width=1, dash="dash"))
    fig.update_xaxes(title_text="Aufträge in der Schicht")
    fig.update_yaxes(title_text="Anteil an den Verspäteten (%)", range=[-3, 105])
    return _base(fig, height=320)


def build_late_curve(rows, current_n: int):
    """Experiment 2: Anteil verspäteter Aufträge ohne und mit Ausfall (in jeder Kopplung gleich)."""
    xs = [r.n for r in rows]
    fig = go.Figure()
    for attr, name, color in (("mean_p0", "zu spät ohne Ausfall", C.COLOR_ONTIME), ("mean_p1", "zu spät mit Ausfall", C.COLOR_LATE)):
        fig.add_trace(go.Scatter(x=xs, y=[100 * getattr(r, attr) for r in rows], mode="lines+markers", name=name,
                                 line=dict(color=color, width=2.5),
                                 hovertemplate=name + ", %{x} Aufträge: %{y:.1f} %<extra></extra>"))
    fig.add_vline(x=current_n, line=dict(color="#555555", width=1, dash="dash"))
    fig.update_xaxes(title_text="Aufträge in der Schicht")
    fig.update_yaxes(title_text="Anteil aller Aufträge (%)", rangemode="tozero")
    return _base(fig, height=260, legend_y=-0.35)


def build_histogram(stats):
    """Experiment 3: Antworten „an der Uhrzeit“, getrennt nach der Antwort am Auftrag; Anteil aller Paare."""
    fig = go.Figure()
    for a, name, color in ((0, "am Auftrag: nein", C.COLOR_LATE), (1, "am Auftrag: ja", C.COLOR_JOB)):
        fig.add_trace(go.Bar(x=list(G.HIST_LABELS), y=[100 * v for v in stats.hist[a]], name=name, marker_color=color,
                             hovertemplate=name + "<br>an der Uhrzeit %{x}: %{y:.2f} % der Paare<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Antwort an der Uhrzeit „ohne Ausfall pünktlich“ (%)", type="category", tickangle=-45)
    fig.update_yaxes(title_text="Anteil der Paare (%)", rangemode="tozero")
    return _base(fig, height=360, legend_y=-0.55)
