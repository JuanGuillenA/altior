"""Reglas de alerta temporal de ALTIOR. No sustituye reglas legales de cómputo de plazos."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

class AlertLevel(str, Enum):
    OVERDUE = "VENCIDA"
    URGENT = "URGENTE"
    SOON = "PRÓXIMA"
    UPCOMING = "PROGRAMADA"
    COMPLETED = "COMPLETADA"
    NO_DUE_DATE = "SIN FECHA"

@dataclass(frozen=True)
class Alert:
    level: AlertLevel
    label: str
    color: str
    remaining: timedelta | None
    blink: bool = False

# Paleta con texto legible; el color nunca será la única señal.
COLORS = {
    AlertLevel.OVERDUE: "#B42318",       # rojo
    AlertLevel.URGENT: "#C2410C",        # naranja oscuro
    AlertLevel.SOON: "#B7791F",           # ámbar
    AlertLevel.UPCOMING: "#237A57",       # verde
    AlertLevel.COMPLETED: "#667085",     # gris
    AlertLevel.NO_DUE_DATE: "#667085",
}

def evaluate_alert(due_at: datetime | None, *, now: datetime | None = None,
                   completed: bool = False, urgent_window: timedelta = timedelta(hours=24),
                   soon_window: timedelta = timedelta(days=3)) -> Alert:
    """Evalúa cualquier tarea, audiencia, evento, trámite o pago con fecha límite.

    Las fechas deben ser ambas conscientes de zona horaria o ambas sin zona horaria.
    Configuración predeterminada: urgente <=24 h; próxima <=3 días; vencida después.
    """
    if completed:
        return Alert(AlertLevel.COMPLETED, "COMPLETADA", COLORS[AlertLevel.COMPLETED], None)
    if due_at is None:
        return Alert(AlertLevel.NO_DUE_DATE, "SIN FECHA LÍMITE", COLORS[AlertLevel.NO_DUE_DATE], None)
    now = now or datetime.now(tz=due_at.tzinfo)
    if (due_at.tzinfo is None) != (now.tzinfo is None):
        raise ValueError("La fecha límite y la hora actual deben usar la misma configuración de zona horaria.")
    remaining = due_at - now
    if remaining.total_seconds() < 0:
        return Alert(AlertLevel.OVERDUE, "VENCIDA", COLORS[AlertLevel.OVERDUE], remaining, True)
    if remaining <= urgent_window:
        return Alert(AlertLevel.URGENT, "VENCE PRONTO · ATENCIÓN INMEDIATA", COLORS[AlertLevel.URGENT], remaining, True)
    if remaining <= soon_window:
        return Alert(AlertLevel.SOON, "PRÓXIMA A VENCER", COLORS[AlertLevel.SOON], remaining)
    return Alert(AlertLevel.UPCOMING, "PROGRAMADA", COLORS[AlertLevel.UPCOMING], remaining)

def format_remaining(alert: Alert) -> str:
    if alert.remaining is None:
        return alert.label
    seconds = int(alert.remaining.total_seconds())
    if seconds < 0:
        seconds = abs(seconds)
        return f"Vencida hace {seconds // 86400} d {(seconds % 86400) // 3600} h"
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    if days:
        return f"Faltan {days} d {hours} h"
    if hours:
        return f"Faltan {hours} h {minutes} min"
    return f"Faltan {minutes} min"
