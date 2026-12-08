const CONFIGURACION_REGIONAL = "es-EC"

/** Las fechas y horas se muestran siempre en la hora de Ecuador continental. */
export const ZONA_HORARIA_ECUADOR = "America/Guayaquil"

const formatoMoneda = new Intl.NumberFormat(CONFIGURACION_REGIONAL, { style: "currency", currency: "USD" })

const formatoFechaLarga = new Intl.DateTimeFormat(CONFIGURACION_REGIONAL, {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: ZONA_HORARIA_ECUADOR,
})

const formatoHora24 = new Intl.DateTimeFormat(CONFIGURACION_REGIONAL, {
  hour: "numeric",
  hourCycle: "h23",
  timeZone: ZONA_HORARIA_ECUADOR,
})

/**
 * Formatea un monto en dólares. Acepta el texto decimal que envía el backend («1234.50»)
 * para no pasar el dinero por números de coma flotante.
 */
export function formatearMoneda(valor: number | `${number}`): string {
  return formatoMoneda.format(valor)
}

export function formatearFechaLarga(fecha: Date): string {
  return formatoFechaLarga.format(fecha)
}

export function saludoSegunHora(fecha: Date): string {
  const hora = Number(formatoHora24.format(fecha))
  if (hora >= 5 && hora < 12) {
    return "Buenos días"
  }
  if (hora >= 12 && hora < 19) {
    return "Buenas tardes"
  }
  return "Buenas noches"
}
