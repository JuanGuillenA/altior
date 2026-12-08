import { CompassIcon } from "lucide-react"
import { Link } from "react-router"

import { EstadoVacio } from "@/components/comunes/EstadoVacio"
import { Button } from "@/components/ui/button"

export function PaginaNoEncontrada() {
  return (
    <section className="rounded-xl border bg-card shadow-tarjeta">
      <title>Página no encontrada · Altior</title>
      <EstadoVacio
        icono={CompassIcon}
        titulo="No encontramos esta página"
        descripcion="Puede que la dirección esté mal escrita o que la página ya no exista."
        accion={
          <Button asChild>
            <Link to="/">Volver al inicio</Link>
          </Button>
        }
      />
    </section>
  )
}
