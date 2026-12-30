import type { Mode, Settings } from './bridge'

/** One request to open a camera. Its identity tells a retry of the same index apart. */
export interface CameraRequest {
  index: number
}

export type Phase =
  | { kind: 'opening' }
  | { kind: 'live'; frame: string }
  | { kind: 'no-signal' }
  | { kind: 'running' }

export interface State {
  mode: Mode
  gokuDelay: string
  staticPlate: boolean
  request: CameraRequest
  phase: Phase
  error: string
}

export type Action =
  | { type: 'pick'; mode: Mode }
  | { type: 'goku-delay'; value: string }
  | { type: 'static-plate'; value: boolean }
  | { type: 'open-camera'; index: number }
  | { type: 'frame'; request: CameraRequest; frame: string }
  | { type: 'no-signal'; request: CameraRequest }
  | { type: 'started' }
  | { type: 'finished'; error: string }

export const LAST_CAMERA = 9

export const initialState = (settings: Settings): State => ({
  mode: settings.modes[0]!,
  gokuDelay: '1',
  staticPlate: false,
  request: { index: settings.camera },
  phase: { kind: 'opening' },
  error: '',
})

export function reduce(state: State, action: Action): State {
  if (action.type === 'finished') {
    return { ...state, request: { ...state.request }, phase: { kind: 'opening' }, error: action.error }
  }
  if (state.phase.kind === 'running') return state
  switch (action.type) {
    case 'pick':
      return { ...state, mode: action.mode, error: '' }
    case 'goku-delay':
      return { ...state, gokuDelay: action.value }
    case 'static-plate':
      return { ...state, staticPlate: action.value }
    case 'open-camera':
      return { ...state, request: { index: action.index }, phase: { kind: 'opening' }, error: '' }
    case 'frame':
      return action.request === state.request
        ? { ...state, phase: { kind: 'live', frame: action.frame } }
        : state
    case 'no-signal':
      return action.request === state.request ? { ...state, phase: { kind: 'no-signal' } } : state
    case 'started':
      return { ...state, phase: { kind: 'running' }, error: '' }
  }
}

/** Same rule as parse_goku_delay in goku_settings.py: empty means 1 second. */
export const isValidDelay = (text: string) => {
  const value = text.trim().replace(',', '.') || '1'
  return /^(\d+\.?\d*|\.\d+)$/.test(value) && Number(value) > 0
}

export const canStart = (state: State) =>
  state.phase.kind === 'live' && (state.mode !== 'goku' || isValidDelay(state.gokuDelay))
