import { useState, useEffect } from 'react'
import './App.css'
import type { Game, ScoredGuess } from './api-types'

// Set VITE_API_URL to point the frontend at another backend
const API_URL = `${import.meta.env.VITE_API_URL ?? 'http://localhost:8000'}/api/v1`
const KEYBOARD = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']

// Sends a request and returns the game. Throws an Error whose message can be shown to the user.
async function request(path: string, body?: object): Promise<Game> {
  let response: Response
  try {
    response = await fetch(API_URL + path, body && {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    throw new Error("Can't reach the server. Check your connection and try again.")
  }
  // Not every response is JSON, e.g. an error page from a proxy in front of the API
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(errorMessage(response.status, data))
  if (data === null) throw new Error('The server sent a response that could not be read.')
  return data
}

function errorMessage(status: number, data: unknown): string {
  const detail = (data as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  // Request validation errors (422) list each problem in an array
  if (Array.isArray(detail)) return 'The request was not valid.'
  return `Something went wrong (error ${status}). Try again shortly.`
}

function App() {
  const [length, setLength] = useState(5)
  const [game, setGame] = useState<Game | null>(null)
  const [guess, setGuess] = useState('')
  const [error, setError] = useState('')

  const playing = game?.status === 'playing'

  // Letters that were gray and never green or yellow in any guess
  const usedLetters = game?.guesses.flatMap((g) => [...g.word].map((letter, i) => ({ letter, feedback: g.feedback[i] }))) ?? []
  const inWord = new Set(usedLetters.filter((u) => u.feedback !== 'incorrect').map((u) => u.letter))
  const notInWord = new Set(usedLetters.map((u) => u.letter).filter((letter) => !inWord.has(letter)))

  // Keep the game id in the URL (?game=...) so a refresh reopens the same game
  function showGame(next: Game) {
    setGame(next)
    setLength(next.length)
    const url = new URL(window.location.href)
    url.searchParams.set('game', next.id)
    window.history.replaceState(null, '', url)
  }

  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get('game')
    if (!id) return
    request(`/games/${id}`)
      .then(showGame)
      .catch((e) => {
        window.history.replaceState(null, '', window.location.pathname)
        setError((e as Error).message)
      })
  }, [])

  async function newGame() {
    setError('')
    try {
      showGame(await request('/games', { length }))
      setGuess('')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function submit() {
    if (!game) return
    setError('')
    setGuess('') // clear first so a double Enter can't submit twice
    try {
      showGame(await request(`/games/${game.id}/guesses`, { word: guess, guess_number: game.guesses.length + 1 }))
    } catch (e) {
      setGuess(guess)
      setError((e as Error).message)
    }
  }

  function press(key: string) {
    if (!game) return
    if (key === 'Enter') {
      if (guess.length === game.length) submit()
    } else if (key === 'Backspace') {
      setGuess(guess.slice(0, -1))
    } else if (guess.length < game.length) {
      setGuess(guess + key)
    }
  }

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (!playing || e.ctrlKey || e.metaKey || e.altKey) return
      if (!/^([a-z]|Enter|Backspace)$/i.test(e.key)) return
      e.preventDefault() // stop Enter from also clicking a focused button
      press(e.key.length === 1 ? e.key.toLowerCase() : e.key)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  })

  // One row per allowed guess: past guesses, then the current guess, then blanks
  const rows: ScoredGuess[] = game
    ? Array.from({ length: game.max_guesses }, (_, i) =>
        game.guesses[i] ?? { word: i === game.guesses.length ? guess : '', feedback: [] })
    : []

  return (
    <>
      <h1>Wordle</h1>

      <select value={length} onChange={(e) => setLength(Number(e.target.value))}>
        {[5, 6, 7, 8].map((n) => <option key={n} value={n}>{n} letters</option>)}
      </select>{' '}
      <button onClick={newGame}>New game</button>

      <p className="message">
        {error}
        {game?.status === 'won' && 'You won!'}
        {game?.status === 'lost' && `You lost! The word was ${game.answer?.toUpperCase()}.`}
      </p>

      {game && rows.map((row, i) => (
        <div className="row" key={i}>
          {Array.from({ length: game.length }, (_, j) => (
            <span className={`tile ${row.feedback[j] ?? ''}`} key={j}>{row.word[j]}</span>
          ))}
        </div>
      ))}

      {playing && (
        <div className="keyboard">
          {KEYBOARD.map((letters) => (
            <div className="row" key={letters}>
              {[...letters].map((k) => (
                <button key={k} onClick={() => press(k)} className={notInWord.has(k) ? 'absent' : ''}>{k}</button>
              ))}
            </div>
          ))}
          <div className="row">
            <button onClick={() => press('Enter')}>Enter</button>
            <button onClick={() => press('Backspace')}>Delete</button>
          </div>
        </div>
      )}
    </>
  )
}

export default App
