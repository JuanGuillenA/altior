import { Route, Routes } from "react-router"

import { EstructuraApp } from "@/components/estructura/EstructuraApp"
import { PaginaAgenda } from "@/modulos/agenda/PaginaAgenda"
import { PaginaClientes } from "@/modulos/clientes/PaginaClientes"
import { PaginaNoEncontrada } from "@/modulos/errores/PaginaNoEncontrada"
import { PaginaExpedientes } from "@/modulos/expedientes/PaginaExpedientes"
import { PaginaHonorarios } from "@/modulos/honorarios/PaginaHonorarios"
import { PaginaInicio } from "@/modulos/inicio/PaginaInicio"
import { PaginaCalculadoraPlazos } from "@/modulos/plazos/PaginaCalculadoraPlazos"
import { PaginaProximamente } from "@/modulos/proximamente/PaginaProximamente"
import { PaginaSistemaDiseno } from "@/modulos/sistema-diseno/PaginaSistemaDiseno"
import { PaginaTareas } from "@/modulos/tareas/PaginaTareas"

export function RutasApp() {
  return (
    <Routes>
      <Route element={<EstructuraApp />}>
        <Route index element={<PaginaInicio />} />
        <Route path="agenda" element={<PaginaAgenda />} />
        <Route path="expedientes" element={<PaginaExpedientes />} />
        <Route path="clientes" element={<PaginaClientes />} />
        <Route path="tareas" element={<PaginaTareas />} />
        <Route path="honorarios" element={<PaginaHonorarios />} />
        <Route path="plazos" element={<PaginaCalculadoraPlazos />} />
        <Route path="proximamente" element={<PaginaProximamente />} />
        <Route path="sistema-de-diseno" element={<PaginaSistemaDiseno />} />
        <Route path="*" element={<PaginaNoEncontrada />} />
      </Route>
    </Routes>
  )
}
