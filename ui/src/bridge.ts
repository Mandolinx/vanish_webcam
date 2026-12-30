/** The Python side of the launcher (class Api in launcher.py). */
export type Mode = 'normal' | 'naruto' | 'particles' | 'goku' | 'itachi'

export interface Settings {
  modes: Mode[]
  camera: number
}

export interface StartOptions {
  mode: Mode
  camera: number
  gokuDelay: string
  staticPlate: boolean
}

export interface StartResult {
  ok: boolean
  error: string
}

export interface Api {
  settings(): Promise<Settings>
  select_camera(index: number): Promise<boolean>
  frame(): Promise<string | null>
  start(options: StartOptions): Promise<StartResult>
}

declare global {
  interface Window {
    pywebview?: { api: Partial<Api> }
  }
}

async function connect(): Promise<Api> {
  if (import.meta.env.DEV) return (await import('./mock')).api
  if (!window.pywebview?.api.settings) {
    await new Promise((resolve) => window.addEventListener('pywebviewready', resolve, { once: true }))
  }
  return window.pywebview!.api as Api
}

const api = connect()

export const getSettings = async () => (await api).settings()
export const selectCamera = async (index: number) => (await api).select_camera(index)
export const getFrame = async () => (await api).frame()
export const start = async (options: StartOptions) => (await api).start(options)
