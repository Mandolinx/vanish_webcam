import { useEffect, useReducer } from 'react'
import { start, type Mode, type Settings } from './bridge'
import { canStart, initialState, isValidDelay, LAST_CAMERA, reduce, type Phase } from './state'
import { useCamera } from './useCamera'

const EFFECTS: Record<Mode, { title: string; detail: string }> = {
  normal: { title: 'Normal Vanish', detail: 'V sign / dissolve' },
  naruto: { title: 'Naruto Vanish', detail: 'Hands together / log and smoke' },
  particles: { title: 'Particles', detail: 'V sign / particles in the wind' },
  goku: { title: 'Goku', detail: 'Two fingers to forehead / adjustable time' },
  itachi: { title: 'Itachi Uchiha Disappear', detail: 'Hands at chest / 3D crows and Sharingan' },
}

export function App({ settings }: { settings: Settings }) {
  const [state, dispatch] = useReducer(reduce, settings, initialState)
  useCamera(state, dispatch)
  const { mode, phase, gokuDelay, staticPlate, error } = state
  const camera = state.request.index
  const running = phase.kind === 'running'
  const ready = canStart(state)
  const delayError = !isValidDelay(gokuDelay)

  const launch = async () => {
    dispatch({ type: 'started' })
    const result = await start({
      mode, camera, gokuDelay, staticPlate: mode === 'itachi' && staticPlate,
    }).catch((reason) => ({ ok: false, error: String(reason) }))
    dispatch({ type: 'finished', error: result.error.replace(/^.*?ERROR:\s*/, '') })
  }

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey) return
      if (target.matches('input[type=text]')) return
      const picked = settings.modes[Number(event.key) - 1]
      if (picked) dispatch({ type: 'pick', mode: picked })
      // A focused button already reacts to Enter by itself.
      else if (event.key === 'Enter' && ready && !target.matches('button')) void launch()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  return (
    <div className="app">
      <header>
        <Logo />
        <h1>VanishCam</h1>
        <p>
          Keys <kbd>1</kbd> to <kbd>{settings.modes.length}</kbd> pick an effect, <kbd>Enter</kbd> starts it
        </p>
      </header>

      <fieldset className="effects" disabled={running}>
        <legend>Effect</legend>
        {settings.modes.map((item, index) => (
          <label key={item} className="card">
            <input
              type="radio"
              name="effect"
              checked={item === mode}
              onChange={() => dispatch({ type: 'pick', mode: item })}
            />
            <span className="number" aria-hidden="true">{index + 1}</span>
            <span className="text">
              <strong>{EFFECTS[item].title}</strong>
              <span>{EFFECTS[item].detail}</span>
            </span>
            <span className="pixels" aria-hidden="true"><i /><i /><i /></span>
          </label>
        ))}
      </fieldset>

      <main>
        <Preview phase={phase} camera={camera} />

        <div className="camera">
          <div className="stepper" role="group" aria-label="Camera">
            <button
              aria-label="Previous camera"
              disabled={running || camera === 0}
              onClick={() => dispatch({ type: 'open-camera', index: camera - 1 })}
            >
              &minus;
            </button>
            <output>CAM {camera}</output>
            <button
              aria-label="Next camera"
              disabled={running || camera === LAST_CAMERA}
              onClick={() => dispatch({ type: 'open-camera', index: camera + 1 })}
            >
              +
            </button>
          </div>
          <button disabled={running} onClick={() => dispatch({ type: 'open-camera', index: camera })}>
            Retry camera
          </button>
        </div>

        <div className="launch">
          <div className="options">
            {mode === 'goku' ? (
              <>
                <label className="field">
                  Hold the gesture for
                  <input
                    type="text"
                    inputMode="decimal"
                    placeholder="1"
                    value={gokuDelay}
                    disabled={running}
                    aria-invalid={delayError}
                    aria-describedby="delay-hint"
                    onChange={(event) => dispatch({ type: 'goku-delay', value: event.target.value })}
                  />
                  seconds
                </label>
                <p id="delay-hint" className={delayError ? 'invalid' : ''} role={delayError ? 'alert' : undefined}>
                  {delayError
                    ? 'Enter a number greater than zero, such as 0.5.'
                    : 'The same time applies to vanishing and reappearing.'}
                </p>
              </>
            ) : mode === 'itachi' ? (
              <>
                <label className="field">
                  <input
                    type="checkbox"
                    checked={staticPlate}
                    disabled={running}
                    aria-describedby="plate-hint"
                    onChange={(event) => dispatch({ type: 'static-plate', value: event.target.checked })}
                  />
                  Freeze the room while vanished
                </label>
                <p id="plate-hint">Fixes a leftover outline of you, but the background stops moving.</p>
              </>
            ) : (
              <p>This effect has no options.</p>
            )}
          </div>
          <button className="start" disabled={!ready} onClick={launch}>Start</button>
        </div>

        {error ? (
          <p className="note error" role="alert">{error}</p>
        ) : (
          <p className="note">
            After you start, step out of the frame for 4 seconds while the empty room is captured.
            Press Q in the effect window to come back here.
          </p>
        )}
      </main>
    </div>
  )
}

function Preview({ phase, camera }: { phase: Phase; camera: number }) {
  if (phase.kind === 'live') {
    return (
      <div className="preview">
        {/* Synchronous decoding: otherwise the picture can blink between two frames. */}
        <img src={`data:image/jpeg;base64,${phase.frame}`} alt="Live webcam preview" decoding="sync" />
      </div>
    )
  }
  return (
    <div className="preview" role="status">
      {phase.kind === 'opening' && <strong>Opening camera {camera}</strong>}
      {phase.kind === 'running' && <strong>Effect running</strong>}
      {phase.kind === 'no-signal' && (
        <>
          <strong>No signal from camera {camera}</strong>
          <p>
            Close other apps that use the webcam and check that camera access is allowed in your
            system&rsquo;s privacy settings. Then retry, or try another camera.
          </p>
        </>
      )}
    </div>
  )
}

function Logo() {
  return (
    <svg viewBox="0 0 92 72" width="37" height="29" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="7.5">
      <path d="M67.5 24V16.500a12.500 12.500 0 0 0-12.500-12.500H16.500A12.500 12.500 0 0 0 4 16.500v39A12.500 12.500 0 0 0 16.500 68H55a12.500 12.500 0 0 0 12.500-12.500V42" />
      <circle cx="36" cy="36" r="15" />
      <path fill="currentColor" stroke="none" d="M64 28h12v12H64zM74 16h10v10H74zM83 6h8v8h-8z" />
    </svg>
  )
}
