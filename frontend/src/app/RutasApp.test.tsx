import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"

import { TooltipProvider } from "@/components/ui/tooltip"
import { RutasApp } from "./RutasApp"
import { ProveedorTema } from "./tema"

function renderizarRuta(ruta: string) {
  render(
    <ProveedorTema>
      <TooltipProvider>
        <MemoryRouter initialEntries={[ruta]}>
          <RutasApp />
        </MemoryRouter>
      </TooltipProvider>
    </ProveedorTema>
  )
}

describe("RutasApp", () => {
  it.each([
    ["/", /^Buen(os|as) (días|tardes|noches)$/],
    ["/agenda", "Agenda"],
    ["/expedientes", "Expedientes"],
    ["/clientes", "Clientes"],
    ["/tareas", "Tareas"],
    ["/honorarios", "Honorarios y pagos"],
    ["/plazos", "Calculadora de plazos y términos"],
    ["/proximamente", "Próximamente"],
    ["/sistema-de-diseno", "Sistema de diseño"],
  ])("la ruta %s muestra su página dentro de la estructura", (ruta, titulo) => {
    renderizarRuta(ruta)

    expect(screen.getByRole("heading", { level: 1, name: titulo })).toBeInTheDocument()
    expect(screen.getAllByRole("navigation", { name: "Navegación principal" }).length).toBeGreaterThan(0)
  })

  it("la calculadora avisa que las reglas están pendientes y no permite calcular", () => {
    renderizarRuta("/plazos")

    expect(screen.getByText("Reglas pendientes de validación")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Calcular vencimiento" })).toBeDisabled()
  })

  it("una ruta desconocida muestra la página no encontrada", () => {
    renderizarRuta("/ruta-que-no-existe")

    expect(screen.getByRole("heading", { name: "No encontramos esta página" })).toBeInTheDocument()
  })
})
