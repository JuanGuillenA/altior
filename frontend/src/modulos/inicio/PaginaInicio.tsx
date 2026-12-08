import {
  CalendarClockIcon,
  CalendarDaysIcon,
  HandCoinsIcon,
  ListChecksIcon,
  MailIcon,
  MessageCircleIcon,
} from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"
import { Panel } from "@/components/comunes/Panel"
import { TarjetaProximamente } from "@/components/comunes/TarjetaProximamente"
import { formatearFechaLarga, saludoSegunHora } from "@/lib/formato"

export function PaginaInicio() {
  const ahora = new Date()

  return (
    <>
      <EncabezadoPagina
        antetitulo={formatearFechaLarga(ahora)}
        titulo={saludoSegunHora(ahora)}
        descripcion="Tu día en el despacho: audiencias, tareas, vencimientos y cobros."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Panel titulo="Agenda de hoy" icono={CalendarDaysIcon} className="lg:col-span-2">
          <EstadoVacio
            compacto
            nivelTitulo="h3"
            icono={CalendarDaysIcon}
            titulo="Sin audiencias para hoy"
            descripcion="Las audiencias del día aparecerán aquí en orden de hora."
          />
        </Panel>
        <Panel titulo="Tareas del día" icono={ListChecksIcon}>
          <EstadoVacio
            compacto
            nivelTitulo="h3"
            icono={ListChecksIcon}
            titulo="Sin tareas para hoy"
            descripcion="Las tareas con fecha de hoy aparecerán aquí."
          />
        </Panel>
        <Panel titulo="Próximos vencimientos" icono={CalendarClockIcon}>
          <EstadoVacio
            compacto
            nivelTitulo="h3"
            icono={CalendarClockIcon}
            titulo="Nada por vencer"
            descripcion="Los plazos y cuotas de los próximos días aparecerán aquí."
          />
        </Panel>
        <Panel titulo="Resumen de cobros" icono={HandCoinsIcon} className="lg:col-span-2">
          <EstadoVacio
            compacto
            nivelTitulo="h3"
            icono={HandCoinsIcon}
            titulo="Aún no hay cobros"
            descripcion="Cuando registres honorarios y abonos, verás aquí lo cobrado y lo pendiente."
          />
        </Panel>
      </div>

      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <TarjetaProximamente
          icono={MailIcon}
          titulo="Correo"
          descripcion="Los correos de tus clientes y expedientes, en el inicio y guardados en cada expediente."
        />
        <TarjetaProximamente
          icono={MessageCircleIcon}
          titulo="WhatsApp"
          descripcion="Avisos de audiencias y recordatorios de pago a tus clientes, con tu aprobación."
        />
      </div>
    </>
  )
}
