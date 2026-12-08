import { CheckIcon, MonitorIcon, MoonIcon, SunIcon } from "lucide-react"

import { useTema, type PreferenciaTema } from "@/app/tema"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

const opciones: { valor: PreferenciaTema; etiqueta: string; icono: typeof SunIcon }[] = [
  { valor: "claro", etiqueta: "Claro", icono: SunIcon },
  { valor: "oscuro", etiqueta: "Oscuro", icono: MoonIcon },
  { valor: "sistema", etiqueta: "Según el sistema", icono: MonitorIcon },
]

export function SelectorTema() {
  const { preferencia, temaAplicado, cambiarPreferencia } = useTema()
  const IconoActual = temaAplicado === "oscuro" ? MoonIcon : SunIcon

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" aria-label="Cambiar el tema">
          <IconoActual aria-hidden="true" className="size-[1.125rem]" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-52">
        <DropdownMenuLabel>Apariencia</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {opciones.map((opcion) => {
          const Icono = opcion.icono
          const seleccionada = preferencia === opcion.valor
          return (
            <DropdownMenuItem key={opcion.valor} onSelect={() => cambiarPreferencia(opcion.valor)}>
              <Icono aria-hidden="true" />
              <span className="flex-1">{opcion.etiqueta}</span>
              {seleccionada && <CheckIcon aria-label="Seleccionado" className="text-muted-foreground" />}
            </DropdownMenuItem>
          )
        })}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
