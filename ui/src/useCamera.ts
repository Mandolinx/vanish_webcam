import { useEffect, useRef, type Dispatch } from 'react'
import { getFrame, selectCamera } from './bridge'
import type { Action, CameraRequest, State } from './state'

const MISSES_BEFORE_NO_SIGNAL = 10
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

/** The only caller of the camera functions: one loop, so its calls never overlap. */
export function useCamera(state: State, dispatch: Dispatch<Action>) {
  const latest = useRef(state)
  useEffect(() => {
    latest.current = state
  })

  useEffect(() => {
    let mounted = true
    const run = async () => {
      let handled: CameraRequest | null = null
      let isOpen = false
      let misses = 0
      while (mounted) {
        const { request, phase } = latest.current
        if (phase.kind === 'running') {
          await sleep(100)
        } else if (request !== handled) {
          handled = request
          misses = 0
          isOpen = await selectCamera(request.index).catch(() => false)
          if (!isOpen) dispatch({ type: 'no-signal', request })
        } else {
          const frame = isOpen ? await getFrame().catch(() => null) : null
          if (frame) {
            misses = 0
            dispatch({ type: 'frame', request, frame })
          } else {
            misses += 1
            if (misses === MISSES_BEFORE_NO_SIGNAL) dispatch({ type: 'no-signal', request })
            await sleep(100)
          }
        }
      }
    }
    void run()
    return () => {
      mounted = false
    }
  }, [dispatch])
}
