import { FolderOpenIcon } from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"

export function PaginaExpedientes() {
  return (
    <>
      <EncabezadoPagina
        titulo="Expedientes"
        descripcion="Procesos del despacho: número de causa, materia, juzgado, partes y actuaciones."
      />
      <section className="rounded-xl border bg-card shadow-tarjeta">
        <EstadoVacio
          icono={FolderOpenIcon}
          titulo="Todavía no hay expedientes"
          descripcion="Cuando registres el primer expediente, aparecerá aquí con su estado y sus próximas audiencias."
        />
      </section>
    </>
  )
}
