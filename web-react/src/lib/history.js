const KEY = 'buai_convs'

export function loadAll() {
  try {
    const a = JSON.parse(localStorage.getItem(KEY) || '[]')
    return Array.isArray(a) ? a : []
  } catch { return [] }
}

function write(list) {
  try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, 50))) } catch { /* ignore */ }
}

export function saveConv(conv) {
  write([conv, ...loadAll().filter(c => c.id !== conv.id)])
}

export function removeConv(id) {
  write(loadAll().filter(c => c.id !== id))
}
