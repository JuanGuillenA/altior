import { MenuIcon, SearchIcon } from "lucide-react"
import { useEffect, useState } from "react"
import { Link } from "react-router"

import { Logotipo } from "@/components/marca/Logotipo"
import { Button } from "@/components/ui/button"
import { PaletaNavegacion, Tecla } from "./PaletaNavegacion"
import { SelectorTema } from "./SelectorTema"

const esApple = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.userAgent)

export function Encabezado({ alAbrirMenu }: { alAbrirMenu: () => void }) {
  const [paletaAbierta, setPaletaAbierta] = useState(false)

  useEffect(() => {
    function alPulsarTecla(evento: KeyboardEvent) {
      if ((evento.metaKey || evento.ctrlKey) && evento.key.toLowerCase() === "k") {
        evento.preventDefault()
        setPaletaAbierta((abierta) => !abierta)
      }
    }
    window.addEventListener("keydown", alPulsarTecla)
    return () => window.removeEventListener("keydown", alPulsarTecla)
  }, [])

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-2 border-b bg-background/75 px-4 backdrop-blur-md sm:px-6 lg:px-10">
      <Button variant="ghost" size="icon" className="-ml-2 lg:hidden" onClick={alAbrirMenu} aria-label="Abrir el menú">
        <MenuIcon aria-hidden="true" className="size-5" />
      </Button>
      <Link to="/" className="rounded-md text-primary lg:hidden dark:text-foreground">
        <Logotipo />
      </Link>

      <button
        type="button"
        onClick={() => setPaletaAbierta(true)}
        className="group hidden h-9 w-full max-w-sm items-center gap-2.5 rounded-lg border bg-card px-3 text-sm text-muted-foreground shadow-tarjeta transition-colors hover:border-input hover:text-foreground md:ml-4 md:flex lg:ml-0"
      >
        <SearchIcon aria-hidden="true" className="size-4" />
        <span className="flex-1 text-left">Ir a una sección…</span>
        <span className="flex items-center gap-1" aria-hidden="true">
          <Tecla>{esApple ? "⌘" : "Ctrl"}</Tecla>
          <Tecla>K</Tecla>
        </span>
      </button>

      <div className="ml-auto flex items-center gap-1">
        <Button
          variant="ghost"
          size="icon"
          className="md:hidden"
          onClick={() => setPaletaAbierta(true)}
          aria-label="Ir a una sección"
        >
          <SearchIcon aria-hidden="true" className="size-[1.125rem]" />
        </Button>
        <SelectorTema />
      </div>

      <PaletaNavegacion abierta={paletaAbierta} alCambiarAbierta={setPaletaAbierta} />
    </header>
  )
}
