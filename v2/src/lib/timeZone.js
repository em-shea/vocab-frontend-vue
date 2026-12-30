/**
 * Where the learner is, by name ('Europe/London'), or undefined if the browser
 * won't say. Read each time, so an open app notices a flight. The server uses it
 * to work out the learner's own day (vocab: practice_service.py).
 */
export function timeZone () {
  try { return Intl.DateTimeFormat().resolvedOptions().timeZone || undefined } catch { return undefined }
}
