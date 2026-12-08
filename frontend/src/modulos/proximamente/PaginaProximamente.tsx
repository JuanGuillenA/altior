import {
  BookOpenIcon,
  ChartColumnIcon,
  GavelIcon,
  LandmarkIcon,
  MailIcon,
  MessageCircleIcon,
  PenToolIcon,
  PiggyBankIcon,
  ReceiptIcon,
} from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { TarjetaProximamente } from "@/components/comunes/TarjetaProximamente"

const modulos = [
  {
    icono: MailIcon,
    titulo: "Correo",
    descripcion: "Envía correos desde Altior con tu cuenta de Gmail y guárdalos en el expediente.",
  },
  {
    icono: ReceiptIcon,
    titulo: "Facturación electrónica",
    descripcion: "Factura tus honorarios con validez ante el SRI y genera el comprobante con tu logotipo.",
  },
  {
    icono: BookOpenIcon,
    titulo: "Biblioteca jurídica",
    descripcion: "Plantillas y minutas del despacho, y leyes tomadas de fuentes oficiales.",
  },
  {
    icono: PiggyBankIcon,
    titulo: "Fondos de terceros",
    descripcion: "Tasas judiciales, peritos, notaría y dinero del cliente en custodia, separados de los honorarios.",
  },
  {
    icono: ChartColumnIcon,
    titulo: "Reportes",
    descripcion: "Ingresos por mes, honorarios pendientes, expedientes por abogado y horas por caso, en Excel y PDF.",
  },
  {
    icono: LandmarkIcon,
    titulo: "Contabilidad",
    descripcion: "Ingresos, gastos y cuentas por pagar del despacho, solo para el administrador.",
  },
  {
    icono: MessageCircleIcon,
    titulo: "WhatsApp",
    descripcion: "Avisos de audiencias y recordatorios de pago a tus clientes, con tu aprobación en un clic.",
  },
  {
    icono: GavelIcon,
    titulo: "SATJE",
    descripcion: "Acceso rápido a tus causas en el sistema de la Función Judicial desde cada expediente.",
  },
  {
    icono: PenToolIcon,
    titulo: "Firma electrónica",
    descripcion: "Firma escritos y documentos PDF con tu propio certificado de firma.",
  },
]

export function PaginaProximamente() {
  return (
    <>
      <EncabezadoPagina
        titulo="Próximamente"
        descripcion="Módulos planificados para las próximas entregas de Altior."
      />
      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {modulos.map((modulo) => (
          <TarjetaProximamente key={modulo.titulo} {...modulo} />
        ))}
      </div>
    </>
  )
}
