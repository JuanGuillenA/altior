import { CircleAlertIcon, InfoIcon, TriangleAlertIcon, type LucideIcon } from "lucide-react"
import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

export type TonoAviso = "informacion" | "advertencia" | "peligro"

const configuracion: Record<TonoAviso, { icono: LucideIcon; estilos: string }> = {
  informacion: { icono: InfoIcon, estilos: "border-border bg-secondary text-secondary-foreground" },
  advertencia: { icono: TriangleAlertIcon, estilos: "border-proximo-borde bg-proximo-fondo text-proximo" },
  peligro: { icono: CircleAlertIcon, estilos: "border-vencido-borde bg-vencido-fondo text-vencido" },
}

type PropiedadesAviso = {
  tono: TonoAviso
  titulo: string
  children?: ReactNode
  className?: string
}

export function Aviso({ tono, titulo, children, className }: PropiedadesAviso) {
  const { icono: Icono, estilos } = configuracion[tono]
  return (
    <div role="note" className={cn("flex gap-3 rounded-xl border p-4", estilos, className)}>
      <Icono aria-hidden="true" className="mt-0.5 size-[1.125rem] shrink-0" />
      <div className="flex flex-col gap-1">
        <p className="text-sm font-semibold">{titulo}</p>
        {children && <div className="text-sm leading-relaxed text-foreground/80">{children}</div>}
      </div>
    </div>
  )
}
