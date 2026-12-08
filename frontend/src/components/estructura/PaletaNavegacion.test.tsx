import { fireEvent, render, screen } from "@testing-library/react"
import { MemoryRouter, useLocation } from "react-router"

import { PaletaNavegacion } from "./PaletaNavegacion"

function RutaActual() {
  return <p data-testid="ruta-actual">{useLocation().pathname}</p>
}

function renderizarPaleta() {
  const alCambiarAbierta = vi.fn()
  render(
    <MemoryRouter initialEntries={["/"]}>
      <PaletaNavegacion abierta alCambiarAbierta={alCambiarAbierta} />
      <RutaActual />
    </MemoryRouter>
  )
  return { alCambiarAbierta }
}

describe("PaletaNavegacion", () => {
  it("filtra sin distinguir tildes y abre la sección con Intro", () => {
    const { alCambiarAbierta } = renderizarPaleta()
    const buscador = screen.getByRole("combobox", { name: "Buscar sección" })

    fireEvent.change(buscador, { target: { value: "proximamente" } })
    expect(screen.getAllByRole("option")).toHaveLength(1)

    fireEvent.keyDown(buscador, { key: "Enter" })
    expect(screen.getByTestId("ruta-actual")).toHaveTextContent("/proximamente")
    expect(alCambiarAbierta).toHaveBeenCalledWith(false)
  })

  it("se mueve entre resultados con las flechas", () => {
    renderizarPaleta()
    const buscador = screen.getByRole("combobox", { name: "Buscar sección" })

    fireEvent.keyDown(buscador, { key: "ArrowDown" })
    fireEvent.keyDown(buscador, { key: "Enter" })

    expect(screen.getByTestId("ruta-actual")).toHaveTextContent("/agenda")
  })

  it("avisa cuando no hay coincidencias", () => {
    renderizarPaleta()
    fireEvent.change(screen.getByRole("combobox", { name: "Buscar sección" }), { target: { value: "xyz" } })

    expect(screen.getByText("No hay secciones que coincidan con «xyz».")).toBeInTheDocument()
  })
})
