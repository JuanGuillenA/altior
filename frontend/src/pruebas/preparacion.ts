import "@testing-library/jest-dom/vitest"

// jsdom no implementa matchMedia ni scrollTo; se simulan con un comportamiento neutro.
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: (consulta: string): MediaQueryList => ({
    matches: false,
    media: consulta,
    onchange: null,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    addListener: () => undefined,
    removeListener: () => undefined,
    dispatchEvent: () => false,
  }),
})

Object.defineProperty(window, "scrollTo", { writable: true, value: () => undefined })
