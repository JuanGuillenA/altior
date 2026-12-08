import {
  CalculatorIcon,
  CalendarDaysIcon,
  FolderOpenIcon,
  LayoutDashboardIcon,
  ListChecksIcon,
  SparklesIcon,
  UsersIcon,
  WalletIcon,
  type LucideIcon,
} from "lucide-react"

export type ElementoNavegacion = {
  titulo: string
  ruta: string
  icono: LucideIcon
}

export type GrupoNavegacion = {
  titulo: string
  elementos: ElementoNavegacion[]
}

export const gruposNavegacion: GrupoNavegacion[] = [
  {
    titulo: "Despacho",
    elementos: [
      { titulo: "Inicio", ruta: "/", icono: LayoutDashboardIcon },
      { titulo: "Agenda", ruta: "/agenda", icono: CalendarDaysIcon },
      { titulo: "Expedientes", ruta: "/expedientes", icono: FolderOpenIcon },
      { titulo: "Clientes", ruta: "/clientes", icono: UsersIcon },
      { titulo: "Tareas", ruta: "/tareas", icono: ListChecksIcon },
      { titulo: "Honorarios", ruta: "/honorarios", icono: WalletIcon },
    ],
  },
  {
    titulo: "Herramientas",
    elementos: [
      { titulo: "Calculadora de plazos", ruta: "/plazos", icono: CalculatorIcon },
      { titulo: "Próximamente", ruta: "/proximamente", icono: SparklesIcon },
    ],
  },
]
