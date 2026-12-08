import { CalendarDaysIcon } from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"

export function PaginaAgenda() {
  return (
    <>
      <EncabezadoPagina
        titulo="Agenda"
        descripcion="Audiencias y diligencias del despacho por mes, semana y día."
      />
      <section className="rounded-xl border bg-card shadow-tarjeta">
        <EstadoVacio
          icono={CalendarDaysIcon}
          titulo="Todavía no hay audiencias"
          descripcion="Cuando registres una audiencia en un expediente, aparecerá en la agenda."
        />
      </section>
    </>
  )
}
