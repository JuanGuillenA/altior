import { CornerDownLeftIcon, SearchIcon } from "lucide-react"
import { useId, useMemo, useState, type KeyboardEvent } from "react"
import { useNavigate } from "react-router"

import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { normalizarTexto } from "@/lib/texto"
import { cn } from "@/lib/utils"
import { gruposNavegacion } from "./navegacion"

type PropiedadesPaleta = {
  abierta: boolean
  alCambiarAbierta: (abierta: boolean) => void
}

const destinos = gruposNavegacion.flatMap((grupo) =>
  grupo.elementos.map((elemento) => ({ ...elemento, grupo: grupo.titulo }))
)

export function PaletaNavegacion({ abierta, alCambiarAbierta }: PropiedadesPaleta) {
  const navegar = useNavigate()
  const idLista = useId()
  const [consulta, setConsulta] = useState("")
  const [indiceActivo, setIndiceActivo] = useState(0)

  const resultados = useMemo(() => {
    const buscado = normalizarTexto(consulta)
    return destinos.filter((destino) => normalizarTexto(destino.titulo).includes(buscado))
  }, [consulta])

  const indice = Math.min(indiceActivo, Math.max(resultados.length - 1, 0))

  function cambiarAbierta(nuevoEstado: boolean) {
    if (!nuevoEstado) {
      setConsulta("")
      setIndiceActivo(0)
    }
    alCambiarAbierta(nuevoEstado)
  }

  function abrir(ruta: string) {
    cambiarAbierta(false)
    navegar(ruta)
  }

  function alPulsarTecla(evento: KeyboardEvent<HTMLInputElement>) {
    if (evento.key === "ArrowDown") {
      evento.preventDefault()
      setIndiceActivo((resultados.length === 0 ? 0 : (indice + 1) % resultados.length))
    } else if (evento.key === "ArrowUp") {
      evento.preventDefault()
      setIndiceActivo(resultados.length === 0 ? 0 : (indice - 1 + resultados.length) % resultados.length)
    } else if (evento.key === "Enter") {
      const destino = resultados[indice]
      if (destino) {
        evento.preventDefault()
        abrir(destino.ruta)
      }
    }
  }

  return (
    <Dialog open={abierta} onOpenChange={cambiarAbierta}>
      <DialogContent
        showCloseButton={false}
        className="top-[18%] translate-y-0 gap-0 overflow-hidden p-0 shadow-elevada sm:max-w-lg"
      >
        <DialogTitle className="sr-only">Ir a una sección</DialogTitle>
        <DialogDescription className="sr-only">
          Escribe el nombre de una sección, muévete con las flechas y pulsa Intro para abrirla.
        </DialogDescription>

        <div className="flex items-center gap-3 border-b px-4">
          <SearchIcon aria-hidden="true" className="size-4 text-muted-foreground" />
          <input
            autoFocus
            role="combobox"
            aria-expanded="true"
            aria-controls={idLista}
            aria-activedescendant={resultados[indice] ? `${idLista}-${indice}` : undefined}
            aria-autocomplete="list"
            aria-label="Buscar sección"
            value={consulta}
            onChange={(evento) => {
              setConsulta(evento.target.value)
              setIndiceActivo(0)
            }}
            onKeyDown={alPulsarTecla}
            placeholder="Ir a una sección…"
            className="h-13 flex-1 bg-transparent text-[0.9375rem] outline-none placeholder:text-muted-foreground"
          />
        </div>

        <ul id={idLista} role="listbox" aria-label="Secciones" className="max-h-80 overflow-y-auto p-2">
          {resultados.length === 0 && (
            <li className="px-3 py-8 text-center text-sm text-muted-foreground">
              No hay secciones que coincidan con «{consulta}».
            </li>
          )}
          {resultados.map((destino, posicion) => {
            const Icono = destino.icono
            const activo = posicion === indice
            return (
              <li
                key={destino.ruta}
                id={`${idLista}-${posicion}`}
                role="option"
                aria-selected={activo}
                onMouseMove={() => setIndiceActivo(posicion)}
                onClick={() => abrir(destino.ruta)}
                className={cn(
                  "flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors",
                  activo ? "bg-accent text-accent-foreground" : "text-foreground"
                )}
              >
                <Icono aria-hidden="true" className="size-4 text-muted-foreground" />
                <span className="flex-1">{destino.titulo}</span>
                <span className="text-xs text-muted-foreground">{destino.grupo}</span>
                {activo && <CornerDownLeftIcon aria-hidden="true" className="size-3.5 text-muted-foreground" />}
              </li>
            )
          })}
        </ul>

        <div className="flex items-center gap-4 border-t bg-muted/40 px-4 py-2.5 text-xs text-muted-foreground">
          <span>
            <Tecla>↑</Tecla> <Tecla>↓</Tecla> para moverte
          </span>
          <span>
            <Tecla>Intro</Tecla> para abrir
          </span>
          <span>
            <Tecla>Esc</Tecla> para cerrar
          </span>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export function Tecla({ children }: { children: string }) {
  return (
    <kbd className="inline-flex h-5 min-w-5 items-center justify-center rounded border bg-background px-1 font-sans text-[0.6875rem] font-medium text-muted-foreground">
      {children}
    </kbd>
  )
}
