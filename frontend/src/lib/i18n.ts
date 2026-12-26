import { createContext, useContext } from "react"
export const LANGS = { en: "English", fr: "Français", es: "Español", de: "Deutsch" }
export type Lang = keyof typeof LANGS
const T = {
  ready: ["Ready", "Prêt", "Listo", "Bereit"], running: ["Running", "En cours", "En curso", "Läuft"], done: ["Finished", "Terminé", "Terminado", "Beendet"],
  start: ["Start", "Démarrer", "Iniciar", "Starten"], stop: ["Stop", "Arrêter", "Detener", "Stoppen"], force: ["Force stop", "Forcer l’arrêt", "Forzar parada", "Abbruch erzwingen"],
  download: ["Download log", "Télécharger le log", "Descargar log", "Log herunterladen"], test: ["Test file", "Fichier de test", "Archivo de prueba", "Testdatei"],
  rate: ["Ramp-up (VU/s)", "Montée (VU/s)", "Rampa (VU/s)", "Anstieg (VU/s)"], stages: ["Stages", "Paliers", "Etapas", "Stufen"], add: ["Add stage", "Ajouter un palier", "Añadir etapa", "Stufe hinzufügen"],
  chart: ["VUs over time", "VU dans le temps", "VU en el tiempo", "VU über Zeit"], screens: ["Screens", "Écrans", "Pantallas", "Bildschirme"], metrics: ["Metrics", "Métriques", "Métricas", "Metriken"],
  errors: ["Errors", "Erreurs", "Errores", "Fehler"], noerror: ["No errors so far", "Aucune erreur pour le moment", "Sin errores por ahora", "Bisher keine Fehler"],
  rpm: ["Runs/min", "Débit /min", "Ejec./min", "Läufe/min"], total: ["Total runs", "Total runs", "Ejecuciones", "Läufe gesamt"], success: ["Success rate", "Réussite", "Éxito", "Erfolgsquote"],
  median: ["Median run", "Médiane run", "Mediana", "Median"], p95: ["P95 run", "P95 run", "P95", "P95"], avg: ["Average", "Moyenne", "Media", "Mittel"], element: ["Element", "Élément", "Elemento", "Element"],
  message: ["Message", "Message", "Mensaje", "Meldung"], count: ["Count", "Occurrences", "Veces", "Anzahl"], last: ["Last seen", "Dernière", "Última", "Zuletzt"],
  search: ["Search…", "Rechercher…", "Buscar…", "Suchen…"], columns: ["Columns", "Colonnes", "Columnas", "Spalten"],
} satisfies Record<string, string[]>
export const LangContext = createContext<Lang>("en")
export function useT() {
  const i = Object.keys(LANGS).indexOf(useContext(LangContext))
  return (key: keyof typeof T) => T[key][i]
}
