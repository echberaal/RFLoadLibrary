import { useEffect, useState } from "react"
export type Vu = { iter: number; status: string; step: string; url: string }
export type Status = { running: boolean; duration: number; start: number; end: number; now: number; passed: number; failed: number
  plan: [number, number][]; history: [number, number][]; vus: Record<string, Vu>
  metrics: { rate: number; iter: number[] | null; tests: [string, number, number, number[] | null][]; errors: [string, string, number, number][] } }
export type Node = { k: string; n: string; c: number[]; s: number[] | null; ch: Node[] }
export type Stage = { id: number; users: number; minutes: number }
export const post = (url: string, body: object = {}) =>
  fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
export function usePoll<T>(url: string, ms: number, active = true) {
  const [data, setData] = useState<T>()
  useEffect(() => {
    if (!active) return
    let timer: number, alive = true
    const load = async () => {
      try { const d = await (await fetch(url)).json(); if (alive) setData(d) } catch { /* serveur arrêté */ }
      if (alive) timer = window.setTimeout(load, ms)
    }
    load()
    return () => { alive = false; clearTimeout(timer) }
  }, [url, ms, active])
  return data
}
export function useScreens() {
  const [screens, set] = useState<Record<string, string>>({})
  useEffect(() => {
    const es = new EventSource("/stream")
    es.onmessage = (e) => { const d = JSON.parse(e.data); set((s) => ({ ...s, [d.vu]: "data:image/jpeg;base64," + d.img })) }
    return () => es.close()
  }, [])
  return screens
}
export const clock = (s: number) => new Date(Math.max(0, s) * 1000).toISOString().slice(11, 19)
export const elapsed = (s?: Status) => (s?.start ? (s.end || s.now) - s.start : 0)
