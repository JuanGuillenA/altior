import {
  CalendarClockIcon,
  CalendarDaysIcon,
  FolderOpenIcon,
  HandCoinsIcon,
  InboxIcon,
  PlusIcon,
  WalletIcon,
} from "lucide-react"
import type { ReactNode } from "react"

import { Aviso } from "@/components/comunes/Aviso"
import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"
import { InsigniaEstado, type EstadoInsignia } from "@/components/comunes/InsigniaEstado"
import { LineaDeTiempo } from "@/components/comunes/LineaDeTiempo"
import { Panel } from "@/components/comunes/Panel"
import { TarjetaIndicador } from "@/components/comunes/TarjetaIndicador"
import { Isotipo, Logotipo } from "@/components/marca/Logotipo"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { formatearMoneda } from "@/lib/formato"
import { cn } from "@/lib/utils"

const filasDeEjemplo: {
  nombre: string
  materia: string
  estado: EstadoInsignia
  textoEstado: string
  saldo: `${number}`
}[] = [
  { nombre: "Expediente de ejemplo A", materia: "Civil", estado: "pagado", textoEstado: "Al día", saldo: "0.00" },
  { nombre: "Expediente de ejemplo B", materia: "Laboral", estado: "proximo", textoEstado: "Cuota próxima", saldo: "450.00" },
  { nombre: "Expediente de ejemplo C", materia: "Inquilinato", estado: "vencido", textoEstado: "Cuota vencida", saldo: "1200.50" },
]

/**
 * Guía visual interna para revisar el sistema de diseño. Los valores son ejemplos.
 * No forma parte del producto: se retira o se limita al entorno de desarrollo antes de la entrega.
 */
export function PaginaSistemaDiseno() {
  return (
    <>
      <EncabezadoPagina
        antetitulo="Guía visual interna"
        titulo="Sistema de diseño"
        descripcion="Colores, tipografía y componentes de Altior en modo claro y oscuro."
      />

      <Aviso tono="informacion" titulo="Los valores de esta página son ejemplos" className="mb-10">
        Esta guía sirve para revisar el aspecto visual. No muestra datos del despacho y no forma parte del producto.
      </Aviso>

      <div className="flex flex-col gap-12">
        <Bloque titulo="Marca">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex h-32 items-center justify-center rounded-xl border bg-card text-primary dark:text-foreground">
              <Logotipo className="scale-125" />
            </div>
            <div className="flex h-32 items-center justify-center gap-6 rounded-xl bg-sidebar text-white">
              <Logotipo className="scale-125" />
              <Isotipo className="size-9" />
            </div>
          </div>
        </Bloque>

        <Bloque titulo="Colores">
          <div className="grid gap-6 lg:grid-cols-3">
            <GrupoColores
              titulo="Base"
              colores={[
                ["Fondo", "bg-background"],
                ["Superficie", "bg-card"],
                ["Texto", "bg-foreground"],
                ["Texto secundario", "bg-muted-foreground"],
                ["Borde", "bg-border"],
              ]}
            />
            <GrupoColores
              titulo="Marca"
              colores={[
                ["Principal", "bg-primary"],
                ["Menú lateral", "bg-sidebar"],
                ["Dorado", "bg-dorado"],
                ["Dorado para texto", "bg-dorado-texto"],
                ["Dorado suave", "bg-dorado-suave"],
              ]}
            />
            <GrupoColores
              titulo="Estados"
              colores={[
                ["Vencido", "bg-vencido"],
                ["Próximo", "bg-proximo"],
                ["Pagado", "bg-pagado"],
                ["Fondo vencido", "bg-vencido-fondo"],
                ["Fondo pagado", "bg-pagado-fondo"],
              ]}
            />
          </div>
        </Bloque>

        <Bloque titulo="Tipografía">
          <div className="flex flex-col gap-5 rounded-xl border bg-card p-6 shadow-tarjeta">
            <p className="etiqueta-seccion">Etiqueta de sección</p>
            <p className="text-[1.75rem] font-semibold tracking-tight">Título de página</p>
            <p className="text-[0.9375rem] font-semibold">Título de sección</p>
            <p className="max-w-2xl text-sm leading-relaxed">
              Texto de cuerpo. Inter con alternativas de lectura más abierta; los títulos llevan un interletrado
              ajustado y los textos largos, un interlineado amplio.
            </p>
            <p className="text-[0.8125rem] text-muted-foreground">Texto de detalle o ayuda.</p>
            <div className="grid max-w-sm grid-cols-2 gap-6 border-t pt-5">
              <div>
                <p className="etiqueta-seccion mb-2">Cifras tabulares</p>
                <div className="cifras flex flex-col items-end text-sm font-medium">
                  <span>{formatearMoneda("1111.11")}</span>
                  <span>{formatearMoneda("12450.00")}</span>
                  <span>{formatearMoneda("380.90")}</span>
                </div>
              </div>
              <div>
                <p className="etiqueta-seccion mb-2">Cifras proporcionales</p>
                <div className="flex flex-col items-end text-sm font-medium [font-variant-numeric:proportional-nums]">
                  <span>{formatearMoneda("1111.11")}</span>
                  <span>{formatearMoneda("12450.00")}</span>
                  <span>{formatearMoneda("380.90")}</span>
                </div>
              </div>
            </div>
          </div>
        </Bloque>

        <Bloque titulo="Botones">
          <div className="flex flex-wrap items-center gap-3 rounded-xl border bg-card p-6 shadow-tarjeta">
            <Button>
              <PlusIcon aria-hidden="true" />
              Nuevo expediente
            </Button>
            <Button variant="secondary">Secundario</Button>
            <Button variant="outline">Contorno</Button>
            <Button variant="ghost">Discreto</Button>
            <Button variant="destructive">Eliminar</Button>
            <Button variant="link">Enlace</Button>
            <Button disabled>Deshabilitado</Button>
          </div>
        </Bloque>

        <Bloque titulo="Estados y avisos">
          <div className="flex flex-col gap-4">
            <div className="flex flex-wrap gap-3 rounded-xl border bg-card p-6 shadow-tarjeta">
              <InsigniaEstado estado="vencido">Vencido</InsigniaEstado>
              <InsigniaEstado estado="proximo">Vence en 2 días</InsigniaEstado>
              <InsigniaEstado estado="pagado">Pagado</InsigniaEstado>
              <InsigniaEstado estado="neutro">Archivado</InsigniaEstado>
            </div>
            <div className="grid gap-4 lg:grid-cols-3">
              <Aviso tono="informacion" titulo="Información">
                Un dato útil para el usuario.
              </Aviso>
              <Aviso tono="advertencia" titulo="Advertencia">
                Algo que requiere atención.
              </Aviso>
              <Aviso tono="peligro" titulo="Error">
                Algo salió mal y cómo resolverlo.
              </Aviso>
            </div>
          </div>
        </Bloque>

        <Bloque titulo="Tarjetas de indicadores">
          <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
            <TarjetaIndicador etiqueta="Audiencias hoy" valor="3" detalle="La próxima a las 10:30" icono={CalendarDaysIcon} />
            <TarjetaIndicador
              etiqueta="Por vencer"
              valor="5"
              detalle="2 vencen mañana"
              icono={CalendarClockIcon}
              tono="proximo"
            />
            <TarjetaIndicador
              etiqueta="Cobrado este mes"
              valor={formatearMoneda("8450.00")}
              detalle="12 abonos registrados"
              icono={HandCoinsIcon}
              tono="pagado"
            />
            <TarjetaIndicador
              etiqueta="Saldo pendiente"
              valor={formatearMoneda("3120.50")}
              detalle="De 6 clientes"
              icono={WalletIcon}
              tono="dorado"
            />
          </div>
        </Bloque>

        <Bloque titulo="Agenda del día">
          <Panel titulo="Agenda de hoy" icono={CalendarDaysIcon} className="max-w-2xl">
            <div className="p-5">
              <LineaDeTiempo
                eventos={[
                  {
                    id: "1",
                    hora: "08:30",
                    titulo: "Audiencia preliminar (ejemplo)",
                    detalle: "Unidad judicial de ejemplo · Sala 3",
                    momento: "pasado",
                  },
                  {
                    id: "2",
                    hora: "10:30",
                    titulo: "Audiencia de juicio (ejemplo)",
                    detalle: "Unidad judicial de ejemplo · Virtual",
                    momento: "en-curso",
                    complemento: <InsigniaEstado estado="proximo">En curso</InsigniaEstado>,
                  },
                  {
                    id: "3",
                    hora: "15:00",
                    titulo: "Reunión con cliente (ejemplo)",
                    detalle: "Oficina del despacho",
                    momento: "proximo",
                  },
                ]}
              />
            </div>
          </Panel>
        </Bloque>

        <Bloque titulo="Tabla">
          <div className="overflow-hidden rounded-xl border bg-card shadow-tarjeta">
            <Table>
              <TableHeader>
                <TableRow className="bg-muted/50 hover:bg-muted/50">
                  <TableHead className="pl-5">Expediente</TableHead>
                  <TableHead>Materia</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead className="pr-5 text-right">Saldo</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filasDeEjemplo.map((fila) => (
                  <TableRow key={fila.nombre}>
                    <TableCell className="pl-5 font-medium">{fila.nombre}</TableCell>
                    <TableCell className="text-muted-foreground">{fila.materia}</TableCell>
                    <TableCell>
                      <InsigniaEstado estado={fila.estado}>{fila.textoEstado}</InsigniaEstado>
                    </TableCell>
                    <TableCell className="cifras pr-5 text-right font-medium">{formatearMoneda(fila.saldo)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </Bloque>

        <Bloque titulo="Formulario">
          <div className="grid max-w-2xl gap-5 rounded-xl border bg-card p-6 shadow-tarjeta sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <Label htmlFor="ejemplo-nombre">Nombre</Label>
              <Input id="ejemplo-nombre" placeholder="Nombre de ejemplo" />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="ejemplo-cedula">Cédula</Label>
              <Input
                id="ejemplo-cedula"
                defaultValue="123"
                aria-invalid="true"
                aria-describedby="ejemplo-cedula-error"
              />
              <p id="ejemplo-cedula-error" className="text-[0.8125rem] text-destructive">
                La cédula debe tener 10 dígitos.
              </p>
            </div>
          </div>
        </Bloque>

        <Bloque titulo="Vacío y carga">
          <div className="grid gap-5 lg:grid-cols-2">
            <div className="rounded-xl border bg-card shadow-tarjeta">
              <EstadoVacio
                nivelTitulo="h3"
                icono={FolderOpenIcon}
                titulo="Todavía no hay expedientes"
                descripcion="Cuando registres el primero, aparecerá aquí."
                accion={
                  <Button size="sm">
                    <PlusIcon aria-hidden="true" />
                    Nuevo expediente
                  </Button>
                }
              />
            </div>
            <div
              className="flex flex-col gap-4 rounded-xl border bg-card p-6 shadow-tarjeta"
              role="status"
              aria-label="Cargando"
            >
              {[0, 1, 2, 3].map((fila) => (
                <div key={fila} className="flex items-center gap-4">
                  <Skeleton className="size-9 rounded-lg" />
                  <div className="flex flex-1 flex-col gap-2">
                    <Skeleton className="h-3.5 w-2/5" />
                    <Skeleton className="h-3 w-3/5" />
                  </div>
                  <Skeleton className="h-5 w-16 rounded-full" />
                </div>
              ))}
            </div>
          </div>
          <div className="mt-5 rounded-xl border bg-card shadow-tarjeta">
            <EstadoVacio
              compacto
              nivelTitulo="h3"
              icono={InboxIcon}
              titulo="Versión compacta"
              descripcion="Para paneles pequeños, como los del inicio."
            />
          </div>
        </Bloque>
      </div>
    </>
  )
}

function Bloque({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <section aria-labelledby={`bloque-${titulo}`}>
      <h2 id={`bloque-${titulo}`} className="mb-4 text-lg font-semibold">
        {titulo}
      </h2>
      {children}
    </section>
  )
}

function GrupoColores({ titulo, colores }: { titulo: string; colores: [string, string][] }) {
  return (
    <div className="rounded-xl border bg-card p-5 shadow-tarjeta">
      <p className="etiqueta-seccion mb-4">{titulo}</p>
      <ul className="flex flex-col gap-3">
        {colores.map(([nombre, clase]) => (
          <li key={nombre} className="flex items-center gap-3">
            <span aria-hidden="true" className={cn("size-8 rounded-lg ring-1 ring-foreground/10", clase)} />
            <span className="text-sm">{nombre}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
