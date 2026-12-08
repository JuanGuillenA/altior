import type { LucideIcon } from "lucide-react"
import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

export type TonoIndicador = "neutro" | "dorado" | "vencido" | "proximo" | "pagado"

const estilosIcono: Record<TonoIndicador, string> = {
  neutro: "bg-secondary text-secondary-foreground",
  dorado: "bg-dorado-suave text-dorado-texto",
  vencido: "bg-vencido-fondo text-vencido",
  proximo: "bg-proximo-fondo text-proximo",
  pagado: "bg-pagado-fondo text-pagado",
}

type PropiedadesTarjetaIndicador = {
  etiqueta: string
  valor: string
  detalle?: ReactNode
  icono?: LucideIcon
  tono?: TonoIndicador
}

export function TarjetaIndicador({ etiqueta, valor, detalle, icono: Icono, tono = "neutro" }: PropiedadesTarjetaIndicador) {
  return (
    <article className="group rounded-xl border bg-card p-5 shadow-tarjeta transition-all duration-200 hover:-translate-y-0.5 hover:shadow-elevada">
      <div className="flex items-center justify-between gap-3">
        <p className="etiqueta-seccion">{etiqueta}</p>
        {Icono && (
          <span className={cn("flex size-8 items-center justify-center rounded-lg", estilosIcono[tono])}>
            <Icono aria-hidden="true" className="size-4" />
          </span>
        )}
      </div>
      <p className="mt-3 cifras text-[1.75rem] leading-none font-semibold tracking-tight">{valor}</p>
      {detalle && <p className="mt-2 text-[0.8125rem] text-muted-foreground">{detalle}</p>}
    </article>
  )
}
