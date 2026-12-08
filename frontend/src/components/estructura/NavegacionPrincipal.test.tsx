import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"

import { TooltipProvider } from "@/components/ui/tooltip"
import { NavegacionPrincipal } from "./NavegacionPrincipal"

function renderizarEn(ruta: string, plegada = false) {
  render(
    <MemoryRouter initialEntries={[ruta]}>
      <TooltipProvider>
        <NavegacionPrincipal plegada={plegada} />
      </TooltipProvider>
    </MemoryRouter>
  )
}

describe("NavegacionPrincipal", () => {
  it("marca como actual solo la sección abierta", () => {
    renderizarEn("/expedientes")

    expect(screen.getByRole("link", { name: "Expedientes" })).toHaveAttribute("aria-current", "page")
    expect(screen.getByRole("link", { name: "Inicio" })).not.toHaveAttribute("aria-current")
  })

  it("mantiene accesibles los nombres de las secciones con el menú plegado", () => {
    renderizarEn("/", true)

    expect(screen.getByRole("link", { name: "Inicio" })).toHaveAttribute("aria-current", "page")
    expect(screen.getByRole("link", { name: "Calculadora de plazos" })).toBeInTheDocument()
  })
})
