import { WalletIcon } from "lucide-react"

import { EncabezadoPagina } from "@/components/comunes/EncabezadoPagina"
import { EstadoVacio } from "@/components/comunes/EstadoVacio"

export function PaginaHonorarios() {
  return (
    <>
      <EncabezadoPagina
        titulo="Honorarios y pagos"
        descripcion="Acuerdos de honorarios, abonos y estado de cuenta de cada cliente."
      />
      <section className="rounded-xl border bg-card shadow-tarjeta">
        <EstadoVacio
          icono={WalletIcon}
          titulo="Todavía no hay acuerdos de honorarios"
          descripcion="Cuando registres un acuerdo en un expediente, verás aquí lo pactado, lo abonado y el saldo."
        />
      </section>
    </>
  )
}
