import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

export type MomentoEvento = "pasado" | "en-curso" | "proximo"

export type EventoLineaDeTiempo = {
  id: string
  hora: string
  titulo: string
  detalle?: string
  momento: MomentoEvento
  complemento?: ReactNode
}

const estilosPunto: Record<MomentoEvento, string> = {
  pasado: "bg-muted-foreground/40",
  "en-curso": "bg-dorado ring-dorado/25",
  proximo: "bg-primary",
}

/** Agenda del día como línea de tiempo: hora a la izquierda, evento a la derecha. */
export function LineaDeTiempo({ eventos }: { eventos: EventoLineaDeTiempo[] }) {
  return (
    <ol className="flex flex-col">
      {eventos.map((evento) => (
        <li key={evento.id} className="group/evento grid grid-cols-[3.5rem_1fr] gap-4">
          <time
            className={cn(
              "cifras pt-px text-right text-sm font-semibold",
              evento.momento === "pasado" ? "text-muted-foreground" : "text-foreground"
            )}
          >
            {evento.hora}
          </time>
          <div className="relative border-l pb-6 pl-5 group-last/evento:border-transparent group-last/evento:pb-0">
            <span
              aria-hidden="true"
              className={cn(
                "absolute top-1.5 -left-[5px] size-2.5 rounded-full ring-4 ring-card",
                estilosPunto[evento.momento],
                evento.momento === "en-curso" && "animate-pulse"
              )}
            />
            <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1">
              <p className={cn("text-sm font-semibold", evento.momento === "pasado" && "text-muted-foreground")}>
                {evento.titulo}
                {evento.momento === "en-curso" && <span className="sr-only"> (en curso)</span>}
              </p>
              {evento.complemento}
            </div>
            {evento.detalle && <p className="mt-0.5 text-[0.8125rem] text-muted-foreground">{evento.detalle}</p>}
          </div>
        </li>
      ))}
    </ol>
  )
}
