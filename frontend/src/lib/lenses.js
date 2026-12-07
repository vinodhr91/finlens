export const LENSES = [
  { id: 'all', label: 'Universal Synthesis (All 4)' },
  { id: 'graham', label: 'Benjamin Graham Lens' },
  { id: 'dorsey', label: 'Pat Dorsey Lens' },
  { id: 'lynch', label: 'Peter Lynch Lens' },
  { id: 'mukherjea', label: 'Saurabh Mukherjee Lens' },
]

export const DEMOS = [
  { ticker: 'AAPL', name: 'Apple Inc.' },
  { ticker: 'MSFT', name: 'Microsoft Corporation' },
  { ticker: 'TSLA', name: 'Tesla, Inc.' },
  { ticker: 'NVDA', name: 'NVIDIA Corporation' },
]

export const lensLabel = (id) => (LENSES.find((l) => l.id === id) || LENSES[0]).label
