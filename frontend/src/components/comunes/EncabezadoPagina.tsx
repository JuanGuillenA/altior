import type { ReactNode } from "react"

type PropiedadesEncabezadoPagina = {
  titulo: string
  descripcion?: string
  antetitulo?: string
  acciones?: ReactNode
}

export function EncabezadoPagina({ titulo, descripcion, antetitulo, acciones }: PropiedadesEncabezadoPagina) {
  return (
    <header className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <title>{`${titulo} · Altior`}</title>
      <div className="flex flex-col gap-1.5">
        {antetitulo && <p className="etiqueta-seccion">{antetitulo}</p>}
        <h1 className="text-2xl font-semibold sm:text-[1.75rem]">{titulo}</h1>
        {descripcion && <p className="max-w-2xl text-sm text-muted-foreground sm:text-[0.9375rem]">{descripcion}</p>}
      </div>
      {acciones && <div className="flex shrink-0 flex-wrap items-center gap-2">{acciones}</div>}
    </header>
  )
}
