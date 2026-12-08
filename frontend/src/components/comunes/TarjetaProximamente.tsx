import type { LucideIcon } from "lucide-react"

import { cn } from "@/lib/utils"

type PropiedadesTarjetaProximamente = {
  icono: LucideIcon
  titulo: string
  descripcion: string
  className?: string
}

export function TarjetaProximamente({ icono: Icono, titulo, descripcion, className }: PropiedadesTarjetaProximamente) {
  return (
    <article
      className={cn(
        "group relative flex flex-col overflow-hidden rounded-xl border bg-card p-5 shadow-tarjeta transition-all duration-200",
        "hover:-translate-y-0.5 hover:border-dorado/40 hover:shadow-elevada",
        className
      )}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-10 -right-10 size-36 rounded-full bg-[radial-gradient(circle,color-mix(in_srgb,var(--dorado)_16%,transparent),transparent_70%)] opacity-0 transition-opacity duration-300 group-hover:opacity-100"
      />
      <div className="flex items-start justify-between gap-4">
        <div className="flex size-10 items-center justify-center rounded-lg bg-dorado-suave text-dorado-texto ring-1 ring-dorado/25">
          <Icono aria-hidden="true" className="size-5" />
        </div>
        <span className="rounded-full border border-dorado/40 px-2.5 py-0.5 text-[0.6875rem] font-semibold tracking-[0.06em] text-dorado-texto uppercase">
          Próximamente
        </span>
      </div>
      <h3 className="mt-4 text-[0.9375rem] font-semibold">{titulo}</h3>
      <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{descripcion}</p>
    </article>
  )
}
