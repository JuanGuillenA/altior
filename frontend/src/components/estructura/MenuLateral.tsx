import { PanelLeftCloseIcon, PanelLeftOpenIcon } from "lucide-react"
import { Link } from "react-router"

import { Logotipo } from "@/components/marca/Logotipo"
import { cn } from "@/lib/utils"
import { NavegacionPrincipal } from "./NavegacionPrincipal"

type PropiedadesMenuLateral = {
  plegado: boolean
  alAlternarPlegado: () => void
}

export function MenuLateral({ plegado, alAlternarPlegado }: PropiedadesMenuLateral) {
  const IconoPlegar = plegado ? PanelLeftOpenIcon : PanelLeftCloseIcon

  return (
    <aside
      className={cn(
        "sticky top-0 hidden h-svh shrink-0 flex-col border-r border-sidebar-border bg-sidebar text-sidebar-foreground transition-[width] duration-200 ease-out lg:flex",
        plegado ? "w-[4.75rem]" : "w-64"
      )}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-48 bg-[radial-gradient(110%_70%_at_0%_0%,color-mix(in_srgb,var(--dorado)_14%,transparent),transparent_70%)]"
      />
      <div className={cn("relative flex h-16 items-center", plegado ? "justify-center px-0" : "px-5")}>
        <Link
          to="/"
          className="rounded-md text-white focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-sidebar-ring"
        >
          <Logotipo soloIsotipo={plegado} />
        </Link>
      </div>

      <div className="relative flex-1 overflow-y-auto px-3 py-4">
        <NavegacionPrincipal plegada={plegado} />
      </div>

      <div className="relative border-t border-sidebar-border p-3">
        <button
          type="button"
          onClick={alAlternarPlegado}
          aria-label={plegado ? "Expandir menú" : "Plegar menú"}
          aria-expanded={!plegado}
          className={cn(
            "flex h-9 w-full items-center gap-3 rounded-lg px-3 text-[0.8125rem] text-sidebar-foreground/80 transition-colors hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground",
            "focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-sidebar-ring",
            plegado && "justify-center px-0"
          )}
        >
          <IconoPlegar aria-hidden="true" className="size-4 shrink-0" />
          <span className={cn(plegado && "sr-only")}>Plegar menú</span>
        </button>
      </div>
    </aside>
  )
}
