import { BrowserRouter } from "react-router"

import { Toaster } from "@/components/ui/sonner"
import { TooltipProvider } from "@/components/ui/tooltip"
import { RutasApp } from "./RutasApp"
import { ProveedorTema } from "./tema"

export function App() {
  return (
    <ProveedorTema>
      <TooltipProvider delayDuration={300}>
        <BrowserRouter>
          <RutasApp />
        </BrowserRouter>
        <Toaster position="top-right" closeButton />
      </TooltipProvider>
    </ProveedorTema>
  )
}
