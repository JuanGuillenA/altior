import type { LucideIcon } from "lucide-react"
import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

type PropiedadesPanel = {
  titulo: string
  icono?: LucideIcon
  acciones?: ReactNode
  className?: string
  children: ReactNode
}

/** Sección con título dentro de una página: agenda del día, tareas, cobros, etc. */
export function Panel({ titulo, icono: Icono, acciones, className, children }: PropiedadesPanel) {
  return (
    <section aria-label={titulo} className={cn("flex flex-col rounded-xl border bg-card shadow-tarjeta", className)}>
      <div className="flex items-center gap-2.5 border-b px-5 py-4">
        {Icono && <Icono aria-hidden="true" className="size-4 text-muted-foreground" />}
        <h2 className="flex-1 text-sm font-semibold">{titulo}</h2>
        {acciones}
      </div>
      <div className="flex flex-1 flex-col justify-center">{children}</div>
    </section>
  )
}
