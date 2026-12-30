import type { Api } from './bridge'

/** Stand-in for Python under `npm run dev`: camera 0 works, 1 sends no frames, the
 * rest do not open. Particles fails to start, the other effects run for two seconds. */
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))
const canvas = document.createElement('canvas')
canvas.width = 640
canvas.height = 360
let camera: number | null = null

export const api: Api = {
  settings: async () => ({ modes: ['normal', 'naruto', 'particles', 'goku', 'itachi'], camera: 0 }),
  select_camera: async (index) => {
    camera = null
    await sleep(600)
    if (index > 1) return false
    camera = index
    return true
  },
  frame: async () => {
    await sleep(33)
    if (camera !== 0) return null
    const context = canvas.getContext('2d')!
    context.fillStyle = '#3a4149'
    context.fillRect(0, 0, 640, 360)
    context.fillStyle = '#c9b8a8'
    context.beginPath()
    context.arc(320 + 90 * Math.sin(performance.now() / 700), 190, 70, 0, 2 * Math.PI)
    context.fill()
    return canvas.toDataURL('image/jpeg', 0.75).split(',')[1]!
  },
  start: async ({ mode }) => {
    camera = null
    await sleep(2000)
    return mode === 'particles'
      ? { ok: false, error: '[Vanish Lab] ERROR: Webcam 0 not available. Close other apps or try --camera 1.' }
      : { ok: true, error: '' }
  },
}
