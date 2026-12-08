import { XIcon } from "lucide-react"
import { useEffect, useState } from "react"
import { Link, Outlet, useLocation } from "react-router"

import { Logotipo } from "@/components/marca/Logotipo"
import { Sheet, SheetClose, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet"
import { Encabezado } from "./Encabezado"
import { MenuLateral } from "./MenuLateral"
import { NavegacionPrincipal } from "./NavegacionPrincipal"

const CLAVE_MENU_PLEGADO = "altior-menu-plegado"

export function EstructuraApp() {
  const { pathname } = useLocation()
  const [menuPlegado, setMenuPlegado] = useState(() => localStorage.getItem(CLAVE_MENU_PLEGADO) === "si")
  const [menuMovilAbierto, setMenuMovilAbierto] = useState(false)

  useEffect(() => {
    window.scrollTo({ top: 0 })
  }, [pathname])

  function alternarPlegado() {
    setMenuPlegado((plegado) => {
      localStorage.setItem(CLAVE_MENU_PLEGADO, plegado ? "no" : "si")
      return !plegado
    })
  }

  return (
    <div className="flex min-h-svh bg-background">
      <a
        href="#contenido"
        className="sr-only z-50 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Saltar al contenido
      </a>

      <MenuLateral plegado={menuPlegado} alAlternarPlegado={alternarPlegado} />

      <Sheet open={menuMovilAbierto} onOpenChange={setMenuMovilAbierto}>
        <SheetContent
          side="left"
          showCloseButton={false}
          className="w-72 max-w-[85vw] gap-0 border-sidebar-border bg-sidebar p-0 text-sidebar-foreground"
        >
          <SheetTitle className="sr-only">Menú</SheetTitle>
          <SheetDescription className="sr-only">Secciones de Altior</SheetDescription>
          <div className="flex h-16 items-center justify-between px-5">
            <Link to="/" onClick={() => setMenuMovilAbierto(false)} className="rounded-md text-white">
              <Logotipo />
            </Link>
            <SheetClose
              aria-label="Cerrar el menú"
              className="flex size-9 items-center justify-center rounded-lg text-sidebar-foreground transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-visible:outline-2 focus-visible:outline-sidebar-ring"
            >
              <XIcon aria-hidden="true" className="size-5" />
            </SheetClose>
          </div>
          <div className="flex-1 overflow-y-auto px-3 py-4">
            <NavegacionPrincipal alNavegar={() => setMenuMovilAbierto(false)} />
          </div>
        </SheetContent>
      </Sheet>

      <div className="flex min-w-0 flex-1 flex-col">
        <Encabezado alAbrirMenu={() => setMenuMovilAbierto(true)} />
        <main id="contenido" tabIndex={-1} className="flex-1 px-4 py-6 outline-none sm:px-6 sm:py-8 lg:px-10">
          <div key={pathname} className="mx-auto w-full max-w-7xl animate-in duration-300 fade-in slide-in-from-bottom-1">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
