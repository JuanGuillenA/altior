import { ListChecksIcon } from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"

export function PaginaTareas() {
  return (
    <>
      <EncabezadoPagina
        titulo="Tareas"
        descripcion="Pendientes del equipo, con responsable y fecha límite."
      />
      <section className="rounded-xl border bg-card shadow-tarjeta">
        <EstadoVacio
          icono={ListChecksIcon}
          titulo="No hay tareas pendientes"
          descripcion="Las tareas del equipo aparecerán aquí, ordenadas por fecha límite."
        />
      </section>
    </>
  )
}
