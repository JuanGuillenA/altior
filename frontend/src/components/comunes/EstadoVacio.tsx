import type { LucideIcon } from "lucide-react"
import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

type PropiedadesEstadoVacio = {
  icono: LucideIcon
  titulo: string
  descripcion: string
  accion?: ReactNode
  nivelTitulo?: "h2" | "h3"
  compacto?: boolean
  className?: string
}

export function EstadoVacio({
  icono: Icono,
  titulo,
  descripcion,
  accion,
  nivelTitulo: Titulo = "h2",
  compacto = false,
  className,
}: PropiedadesEstadoVacio) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center",
        compacto ? "px-4 py-8" : "px-6 py-16",
        className
      )}
    >
      <div className={cn("relative", compacto ? "mb-4" : "mb-6")}>
        <div aria-hidden="true" className="absolute -inset-3 rounded-full border border-dashed border-border" />
        <div
          className={cn(
            "relative flex items-center justify-center rounded-full bg-muted text-muted-foreground ring-1 ring-border",
            compacto ? "size-10" : "size-12"
          )}
        >
          <Icono aria-hidden="true" className={compacto ? "size-[1.125rem]" : "size-5"} />
        </div>
      </div>
      <Titulo className="text-[0.9375rem] font-semibold">{titulo}</Titulo>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">{descripcion}</p>
      {accion && <div className="mt-5">{accion}</div>}
    </div>
  )
}
