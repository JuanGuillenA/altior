import { cn } from "@/lib/utils"

/**
 * Isotipo de Altior: una «A» que asciende hacia un rombo dorado.
 * «Altior» significa «más alto»: la cima es el detalle de la marca.
 */
export function Isotipo({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" aria-hidden="true" className={cn("shrink-0", className)}>
      <path d="M5.5 27 L14.1 10.2" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round" />
      <path d="M17.9 10.2 L26.5 27" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round" />
      <path d="M8.9 20.5 H23.1" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round" />
      <path d="M16 2.6 L19.1 5.7 L16 8.8 L12.9 5.7 Z" fill="var(--dorado)" />
    </svg>
  )
}

type PropiedadesLogotipo = {
  className?: string
  soloIsotipo?: boolean
}

export function Logotipo({ className, soloIsotipo = false }: PropiedadesLogotipo) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <Isotipo className="size-7" />
      {soloIsotipo ? (
        <span className="sr-only">Altior</span>
      ) : (
        <span className="text-[1.125rem] leading-none font-semibold tracking-[-0.01em]">Altior</span>
      )}
    </span>
  )
}
