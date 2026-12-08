/** Pasa a minúsculas y quita tildes, para comparar textos en búsquedas («Pérez» coincide con «perez»). */
export function normalizarTexto(texto: string): string {
  return texto.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLocaleLowerCase("es-EC").trim()
}
