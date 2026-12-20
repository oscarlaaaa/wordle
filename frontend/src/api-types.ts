// The API's response types. These copy the types in backend/services/game_service.py,
// and backend/tests/test_api_types.py fails if the two stop matching.

export type Feedback = 'correct' | 'misplaced' | 'incorrect'

export type ScoredGuess = {
  word: string
  feedback: Feedback[]
}

export type Game = {
  id: string
  length: number
  max_guesses: number
  status: 'playing' | 'won' | 'lost'
  guesses: ScoredGuess[]
  answer: string | null // only sent once the game is over
}
