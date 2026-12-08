import { normalizarTexto } from "./texto"

describe("normalizarTexto", () => {
  it("quita tildes y pasa a minúsculas para comparar", () => {
    expect(normalizarTexto("  Pérez Ñuño ")).toBe("perez nuno")
    expect(normalizarTexto("CALCULADORA DE PLAZOS")).toBe("calculadora de plazos")
  })
})
