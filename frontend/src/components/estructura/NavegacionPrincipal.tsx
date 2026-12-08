import { NavLink } from "react-router"

import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { cn } from "@/lib/utils"
import { gruposNavegacion, type ElementoNavegacion } from "./navegacion"

type PropiedadesNavegacion = {
  plegada?: boolean
  alNavegar?: () => void
}

export function NavegacionPrincipal({ plegada = false, alNavegar }: PropiedadesNavegacion) {
  return (
    <nav aria-label="Navegación principal" className="flex flex-col gap-6">
      {gruposNavegacion.map((grupo) => (
        <div key={grupo.titulo} className="flex flex-col gap-1">
          <p
            className={cn(
              "px-3 pb-1 text-[0.6875rem] font-semibold tracking-[0.08em] text-sidebar-foreground/70 uppercase transition-opacity",
              plegada && "sr-only"
            )}
          >
            {grupo.titulo}
          </p>
          <ul className="flex flex-col gap-0.5">
            {grupo.elementos.map((elemento) => (
              <li key={elemento.ruta}>
                <EnlaceNavegacion elemento={elemento} plegada={plegada} alNavegar={alNavegar} />
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  )
}

type PropiedadesEnlace = {
  elemento: ElementoNavegacion
  plegada: boolean
  alNavegar?: () => void
}

function EnlaceNavegacion({ elemento, plegada, alNavegar }: PropiedadesEnlace) {
  const Icono = elemento.icono
  const enlace = (
    <NavLink
      to={elemento.ruta}
      end={elemento.ruta === "/"}
      onClick={alNavegar}
      className={({ isActive }) =>
        cn(
          "group/enlace relative flex h-10 items-center gap-3 rounded-lg px-3 text-[0.875rem] font-medium text-sidebar-foreground transition-colors duration-150",
          "hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground",
          "focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-sidebar-ring",
          isActive && "bg-sidebar-accent text-sidebar-accent-foreground",
          plegada && "justify-center px-0"
        )
      }
    >
      {({ isActive }) => (
        <>
          <span
            aria-hidden="true"
            className={cn(
              "absolute top-2 bottom-2 left-0 w-0.5 rounded-full bg-sidebar-primary opacity-0 transition-opacity",
              isActive && "opacity-100"
            )}
          />
          <Icono
            aria-hidden="true"
            className={cn(
              "size-[1.125rem] shrink-0 transition-colors",
              isActive ? "text-sidebar-primary" : "text-sidebar-foreground/70 group-hover/enlace:text-sidebar-accent-foreground"
            )}
          />
          <span className={cn("truncate", plegada && "sr-only")}>{elemento.titulo}</span>
        </>
      )}
    </NavLink>
  )

  if (!plegada) {
    return enlace
  }

  return (
    <Tooltip>
      <TooltipTrigger asChild>{enlace}</TooltipTrigger>
      <TooltipContent side="right" sideOffset={10}>
        {elemento.titulo}
      </TooltipContent>
    </Tooltip>
  )
}
