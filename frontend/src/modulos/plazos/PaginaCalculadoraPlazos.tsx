import { CalculatorIcon, ScaleIcon } from "lucide-react"

import { Aviso } from "@/components/comunes/Aviso"
import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectTrigger, SelectValue } from "@/components/ui/select"

/**
 * La calculadora no calcula: las reglas de plazos y términos están pendientes de validación
 * por un abogado (decisiones-v1.md, decisión 7). Esta pantalla muestra cómo será y por qué aún no funciona.
 */
export function PaginaCalculadoraPlazos() {
  return (
    <>
      <EncabezadoPagina
        titulo="Calculadora de plazos y términos"
        descripcion="Calcula la fecha de vencimiento de un término según el tipo de proceso, los días hábiles y los feriados nacionales y locales."
      />

      <Aviso tono="advertencia" titulo="Reglas pendientes de validación" className="mb-6">
        La calculadora no hará ningún cálculo hasta que un abogado valide las reglas de cada tipo de proceso, los
        días hábiles, los feriados nacionales y locales por cantón y las suspensiones extraordinarias de términos.
      </Aviso>

      <div className="grid gap-6 lg:grid-cols-5">
        <section
          aria-labelledby="titulo-calculo"
          className="rounded-xl border bg-card p-6 shadow-tarjeta lg:col-span-3"
        >
          <div className="mb-6 flex items-center gap-3">
            <span className="flex size-9 items-center justify-center rounded-lg bg-secondary text-secondary-foreground">
              <CalculatorIcon aria-hidden="true" className="size-[1.125rem]" />
            </span>
            <div>
              <h2 id="titulo-calculo" className="text-[0.9375rem] font-semibold">
                Datos del término
              </h2>
              <p className="text-[0.8125rem] text-muted-foreground">Vista previa: los campos se habilitarán con las reglas validadas.</p>
            </div>
          </div>

          <fieldset disabled className="grid gap-5 sm:grid-cols-2">
            <legend className="sr-only">Datos del término (deshabilitados)</legend>
            <div className="flex flex-col gap-2 sm:col-span-2">
              <Label htmlFor="tipo-proceso">Tipo de proceso</Label>
              <Select disabled>
                <SelectTrigger id="tipo-proceso" className="w-full">
                  <SelectValue placeholder="Selecciona el tipo de proceso" />
                </SelectTrigger>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="fecha-notificacion">Fecha de notificación</Label>
              <Input id="fecha-notificacion" type="date" />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="termino-dias">Término (días)</Label>
              <Input id="termino-dias" type="number" inputMode="numeric" placeholder="Ej.: 10" />
            </div>
            <div className="flex flex-col gap-2 sm:col-span-2">
              <Label htmlFor="canton">Cantón de la unidad judicial</Label>
              <Select disabled>
                <SelectTrigger id="canton" className="w-full">
                  <SelectValue placeholder="Selecciona el cantón" />
                </SelectTrigger>
              </Select>
            </div>
            <div className="sm:col-span-2">
              <Button type="button" className="w-full sm:w-auto">
                Calcular vencimiento
              </Button>
            </div>
          </fieldset>
        </section>

        <aside className="flex flex-col gap-4 rounded-xl border border-dashed bg-superficie p-6 lg:col-span-2">
          <span className="flex size-9 items-center justify-center rounded-lg bg-dorado-suave text-dorado-texto ring-1 ring-dorado/25">
            <ScaleIcon aria-hidden="true" className="size-[1.125rem]" />
          </span>
          <h2 className="text-[0.9375rem] font-semibold">Cómo funcionará</h2>
          <ul className="flex list-disc flex-col gap-2 pl-5 text-sm text-muted-foreground marker:text-dorado">
            <li>Cuenta solo los días hábiles del tipo de proceso elegido.</li>
            <li>Descuenta los feriados nacionales y los locales del cantón.</li>
            <li>Aplica las suspensiones extraordinarias de términos vigentes.</li>
            <li>Cada resultado llevará el aviso de que es una ayuda y debe verificarse.</li>
          </ul>
        </aside>
      </div>
    </>
  )
}
