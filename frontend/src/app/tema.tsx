import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react"

export type PreferenciaTema = "claro" | "oscuro" | "sistema"
export type TemaAplicado = "claro" | "oscuro"

const CLAVE_ALMACENAMIENTO = "altior-tema"
const CONSULTA_MODO_OSCURO = "(prefers-color-scheme: dark)"
const PREFERENCIAS: readonly PreferenciaTema[] = ["claro", "oscuro", "sistema"]

type ContextoTema = {
  preferencia: PreferenciaTema
  temaAplicado: TemaAplicado
  cambiarPreferencia: (preferencia: PreferenciaTema) => void
}

const ContextoDeTema = createContext<ContextoTema | undefined>(undefined)

function esPreferencia(valor: string | null): valor is PreferenciaTema {
  return PREFERENCIAS.some((preferencia) => preferencia === valor)
}

function leerPreferenciaGuardada(): PreferenciaTema {
  const guardada = localStorage.getItem(CLAVE_ALMACENAMIENTO)
  return esPreferencia(guardada) ? guardada : "sistema"
}

function temaDelSistema(): TemaAplicado {
  return window.matchMedia(CONSULTA_MODO_OSCURO).matches ? "oscuro" : "claro"
}

function aplicarTema(tema: TemaAplicado) {
  const raiz = document.documentElement
  raiz.classList.add("sin-transiciones")
  raiz.classList.toggle("dark", tema === "oscuro")
  raiz.style.colorScheme = tema === "oscuro" ? "dark" : "light"
  requestAnimationFrame(() => {
    requestAnimationFrame(() => raiz.classList.remove("sin-transiciones"))
  })
}

export function ProveedorTema({ children }: { children: ReactNode }) {
  const [preferencia, setPreferencia] = useState<PreferenciaTema>(leerPreferenciaGuardada)
  const [temaSistema, setTemaSistema] = useState<TemaAplicado>(temaDelSistema)

  useEffect(() => {
    const consulta = window.matchMedia(CONSULTA_MODO_OSCURO)
    const alCambiar = () => setTemaSistema(consulta.matches ? "oscuro" : "claro")
    consulta.addEventListener("change", alCambiar)
    return () => consulta.removeEventListener("change", alCambiar)
  }, [])

  const temaAplicado: TemaAplicado = preferencia === "sistema" ? temaSistema : preferencia

  useEffect(() => {
    aplicarTema(temaAplicado)
  }, [temaAplicado])

  const cambiarPreferencia = useCallback((nueva: PreferenciaTema) => {
    localStorage.setItem(CLAVE_ALMACENAMIENTO, nueva)
    setPreferencia(nueva)
  }, [])

  const valor = useMemo(
    () => ({ preferencia, temaAplicado, cambiarPreferencia }),
    [preferencia, temaAplicado, cambiarPreferencia]
  )

  return <ContextoDeTema.Provider value={valor}>{children}</ContextoDeTema.Provider>
}

export function useTema(): ContextoTema {
  const contexto = useContext(ContextoDeTema)
  if (!contexto) {
    throw new Error("useTema debe usarse dentro de ProveedorTema.")
  }
  return contexto
}
