import { formatearFechaLarga, formatearMoneda, saludoSegunHora } from "./formato"

describe("formatearMoneda", () => {
  it("usa dólares con punto de miles y coma decimal", () => {
    expect(formatearMoneda("1234.5")).toBe("$1.234,50")
    expect(formatearMoneda("1234567.89")).toBe("$1.234.567,89")
    expect(formatearMoneda(0)).toBe("$0,00")
  })

  it("respeta los centavos del texto decimal sin errores de coma flotante", () => {
    expect(formatearMoneda("0.10")).toBe("$0,10")
    expect(formatearMoneda("999999999.99")).toBe("$999.999.999,99")
  })
})

describe("formatearFechaLarga", () => {
  it("muestra la fecha en la hora de Ecuador aunque en UTC ya sea el día siguiente", () => {
    const nocheEnEcuador = new Date("2026-12-09T03:00:00Z")
    expect(formatearFechaLarga(nocheEnEcuador)).toBe("martes, 8 de diciembre de 2026")
  })
})

describe("saludoSegunHora", () => {
  it("saluda según la hora de Ecuador", () => {
    expect(saludoSegunHora(new Date("2026-12-08T13:00:00Z"))).toBe("Buenos días")
    expect(saludoSegunHora(new Date("2026-12-08T18:00:00Z"))).toBe("Buenas tardes")
    expect(saludoSegunHora(new Date("2026-12-09T02:00:00Z"))).toBe("Buenas noches")
  })
})
