import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

export type EstadoInsignia = "vencido" | "proximo" | "pagado" | "neutro"

const estilos: Record<EstadoInsignia, string> = {
  vencido: "border-vencido-borde bg-vencido-fondo text-vencido",
  proximo: "border-proximo-borde bg-proximo-fondo text-proximo",
  pagado: "border-pagado-borde bg-pagado-fondo text-pagado",
  neutro: "border-border bg-muted text-muted-foreground",
}

export function InsigniaEstado({ estado, children }: { estado: EstadoInsignia; children: ReactNode }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap",
        estilos[estado]
      )}
    >
      <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
      {children}
    </span>
  )
}
