import { UsersIcon } from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"

export function PaginaClientes() {
  return (
    <>
      <EncabezadoPagina
        titulo="Clientes"
        descripcion="Personas naturales y jurídicas que representa el despacho."
      />
      <section className="rounded-xl border bg-card shadow-tarjeta">
        <EstadoVacio
          icono={UsersIcon}
          titulo="Todavía no hay clientes"
          descripcion="Cuando registres el primer cliente, verás aquí su ficha, sus expedientes y su estado de cuenta."
        />
      </section>
    </>
  )
}
