// Fails the build if UI copy contains advisory or evaluative vocabulary.
// Mirrors BANNED_TERMS in backend/app/compliance.py. Files that explain the rules
// (and so must name the words) opt out with the comment "copy-lint: explains-rules".
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'

const BANNED = ['buy', 'sell', 'hold', 'strong', 'weak', 'pass', 'passes', 'fail', 'fails', 'failed', 'meets', 'threshold',
  'watch item', 'undervalued', 'overvalued', 'attractive', 'cheap', 'expensive', 'bargain', 'recommend', 'recommended',
  'recommendation', 'target price', 'price target', 'rating', 'score', 'grade', 'verdict', 'outperform', 'underperform',
  'bullish', 'bearish', 'red flag', 'green flag', 'healthy', 'unhealthy', 'good', 'bad', 'excellent', 'poor', 'risky',
  'safe bet', 'must own', 'top pick', 'multibagger']
const re = new RegExp(`\\b(${BANNED.map((w) => w.replace(/ /g, '\\s+')).join('|')})\\b`, 'gi')
const ALLOWED_LINES = [/DISCLAIMER\s*=/, /^\s*'Educational analysis tool/]

const files = []
const walk = (d) => readdirSync(d).forEach((f) => { const p = join(d, f); statSync(p).isDirectory() ? walk(p) : /\.(jsx?|html)$/.test(f) && files.push(p) })
walk('src'); files.push('index.html')

let hits = 0
for (const file of files) {
  const text = readFileSync(file, 'utf8')
  if (text.includes('copy-lint: explains-rules')) continue
  // Only check human-readable copy: JSX text and string literals, not identifiers or class names.
  text.split('\n').forEach((line, i) => {
    if (ALLOWED_LINES.some((r) => r.test(line))) return
    const copy = [...line.matchAll(/>([^<>{}]+)</g)].map((m) => m[1])
      .concat([...line.matchAll(/(['"`])((?:(?!\1).)*)\1/g)].map((m) => m[2]).filter((s) => /\s/.test(s) && !/^[\w\s:\-/[\].#%()&,>=]+$/.test(s) || /^[A-Z][a-z]/.test(s)))
    for (const c of copy) for (const m of c.matchAll(re)) { hits++; console.log(`${file}:${i + 1}: banned term "${m[0]}" in: ${c.trim()}`) }
  })
}
if (hits) { console.error(`copy-lint: ${hits} banned term(s) found`); process.exit(1) }
console.log(`copy-lint: ${files.length} files clean`)
