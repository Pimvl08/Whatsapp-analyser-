// Schema-agnostische normalizer voor TikTok-exports.
//
// TikTok verandert de sleutelnamen van de export af en toe ("Activity" vs
// "Your Activity", "Date" vs "date", "Video Browsing History" vs "Watch History").
// Daarom lopen we de hele boom af en herkennen we lijsten aan hun pad, in plaats
// van één vast pad te verwachten.

import { emptyNormalized, type Normalized } from './types'

type Obj = Record<string, unknown>

const keyCache = new Map<string, string>()
export function normKey(k: string): string {
  let n = keyCache.get(k)
  if (n === undefined) {
    n = k.toLowerCase().replace(/[^a-z0-9]/g, '')
    if (keyCache.size < 5000) keyCache.set(k, n)
  }
  return n
}

const EMPTY = new Set(['', 'n/a', 'na', 'none', 'null', 'undefined', '-'])

function clean(v: unknown): string | undefined {
  if (v === null || v === undefined) return undefined
  if (typeof v === 'number' || typeof v === 'boolean') return String(v)
  if (typeof v !== 'string') return undefined
  const s = v.trim()
  return EMPTY.has(s.toLowerCase()) ? undefined : s
}

/** Pak het eerste veld dat (case/spatie-ongevoelig) overeenkomt met een van de namen. */
function pick(o: Obj, ...names: string[]): unknown {
  for (const k in o) {
    const nk = normKey(k)
    for (const n of names) if (nk === n) return o[k]
  }
  return undefined
}

function pickStr(o: Obj, ...names: string[]): string | undefined {
  return clean(pick(o, ...names))
}

function toNum(v: unknown): number {
  if (typeof v === 'number') return v
  const s = clean(v)
  if (!s) return 0
  // "1.234", "1,234", "12K" en "€ 4,99" komen allemaal voor
  const m = s.replace(/\s/g, '').match(/-?[\d.,]+[kKmM]?/)
  if (!m) return 0
  let raw = m[0]
  let mult = 1
  if (/[kK]$/.test(raw)) { mult = 1e3; raw = raw.slice(0, -1) }
  else if (/[mM]$/.test(raw)) { mult = 1e6; raw = raw.slice(0, -1) }
  if (/^\d{1,3}([.,]\d{3})+$/.test(raw)) raw = raw.replace(/[.,]/g, '')
  else raw = raw.replace(',', '.')
  const n = parseFloat(raw)
  return Number.isFinite(n) ? n * mult : 0
}

const DATE_RE = /(\d{4})-(\d{1,2})-(\d{1,2})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?/

/** TikTok-tijden zijn UTC ("2024-03-15 21:34:12", soms met " UTC" erachter). */
export function parseDate(v: unknown): number {
  if (typeof v === 'number') return v > 1e12 ? v : v * 1000
  if (typeof v !== 'string') return NaN
  const m = DATE_RE.exec(v)
  if (m) return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0))
  const t = v.trim()
  if (/^\d{10,13}$/.test(t)) return t.length > 10 ? +t : +t * 1000
  return Date.parse(t)
}

function itemDate(o: Obj): number {
  return parseDate(pick(o, 'date', 'time', 'timestamp', 'createtime', 'datetime', 'createdate'))
}

function itemLink(o: Obj): string | undefined {
  return pickStr(o, 'link', 'videolink', 'url', 'videourl', 'sharelink')
}

function cleanChatName(raw: string): string {
  return raw
    .replace(/^chat\s*history\s*with\s*/i, '')
    .replace(/^chat\s*with\s*/i, '')
    .replace(/:\s*$/, '')
    .trim() || raw
}

/** push(...arr) knalt bij 100k+ items uit de stack, dus gewoon een lus. */
function pushAll<T>(target: T[], src: T[]) {
  for (let i = 0; i < src.length; i++) target.push(src[i])
}

function isObj(v: unknown): v is Obj {
  return typeof v === 'object' && v !== null && !Array.isArray(v)
}

interface Ctx {
  out: Normalized
  claimed: Set<unknown>
}

function note(ctx: Ctx, what: string) {
  if (!ctx.out.found.includes(what)) ctx.out.found.push(what)
}

/** Probeert een lijst te herkennen. Geeft true terug als de lijst is opgeslokt. */
function classify(ctx: Ctx, path: string, rawKey: string, arr: unknown[]): boolean {
  const out = ctx.out
  const objs = arr.filter(isObj) as Obj[]
  const has = (re: RegExp) => re.test(path)

  // Strings-lijsten (bijv. hashtags of interesses als losse strings)
  if (objs.length === 0) {
    const strs = arr.filter((x): x is string => typeof x === 'string')
    if (!strs.length) return false
    if (has(/adinterest|interestcategor/)) { pushAll(out.adInterests, strs); note(ctx, 'advertentie-interesses'); return true }
    if (has(/favoritehashtag/)) { out.favoriteHashtags += strs.length; return true }
    return false
  }

  // Directe berichten: elke lijst onder ChatHistory is één gesprek
  if (has(/chathistory|directmessage|chatlist/)) {
    const chat = cleanChatName(rawKey)
    for (const o of objs) {
      const t = itemDate(o)
      if (Number.isNaN(t)) continue
      out.dms.push({ chat, t, from: pickStr(o, 'from', 'sender', 'fromuser'), text: pickStr(o, 'content', 'message', 'text') })
    }
    note(ctx, 'DM’s')
    return true
  }

  const timed = () => {
    const res: { t: number; link?: string }[] = []
    for (const o of objs) {
      const t = itemDate(o)
      if (!Number.isNaN(t)) res.push({ t, link: itemLink(o) })
    }
    return res
  }

  if (has(/browsinghistory|watchhistory|videobrowsing|viewhistory/) && !has(/live/)) {
    pushAll(out.watch, timed()); note(ctx, 'kijkgeschiedenis'); return true
  }
  if (has(/favoritevideo|favouritevideo|collection/)) {
    pushAll(out.favorites, timed()); note(ctx, 'favorieten'); return true
  }
  if (has(/favoritesound|favouritesound/)) { out.favoriteSounds += objs.length; note(ctx, 'favoriete geluiden'); return true }
  if (has(/favoriteeffect|favouriteeffect/)) { out.favoriteEffects += objs.length; note(ctx, 'favoriete effecten'); return true }
  if (has(/favoritehashtag|favouritehashtag/)) { out.favoriteHashtags += objs.length; return true }
  if (has(/itemfavoritelist|likelist|likedvideo|likehistory/)) {
    pushAll(out.likes, timed()); note(ctx, 'likes'); return true
  }
  if (has(/search/)) {
    for (const o of objs) {
      const t = itemDate(o)
      const term = pickStr(o, 'searchterm', 'term', 'keyword', 'query', 'search', 'searchkeyword')
      if (!Number.isNaN(t) && term) out.searches.push({ t, term })
    }
    note(ctx, 'zoekgeschiedenis'); return true
  }
  if (has(/sharehistory|sharelist|shares/)) {
    for (const o of objs) {
      const t = itemDate(o)
      if (Number.isNaN(t)) continue
      out.shares.push({ t, method: pickStr(o, 'method', 'sharemethod', 'channel'), content: pickStr(o, 'sharedcontent', 'content', 'type'), link: itemLink(o) })
    }
    note(ctx, 'gedeelde video’s'); return true
  }
  if (has(/comment/)) {
    for (const o of objs) {
      const t = itemDate(o)
      const text = pickStr(o, 'comment', 'comments', 'content', 'text', 'commenttext')
      if (!Number.isNaN(t) && text) out.comments.push({ t, text })
    }
    note(ctx, 'reacties'); return true
  }
  if (has(/fanslist|follower|fans/)) {
    for (const o of objs) {
      const t = itemDate(o)
      if (!Number.isNaN(t)) out.followers.push({ t, user: pickStr(o, 'username', 'user', 'uniqueid', 'name') })
    }
    note(ctx, 'volgers'); return true
  }
  if (has(/following/)) {
    for (const o of objs) {
      const t = itemDate(o)
      if (!Number.isNaN(t)) out.following.push({ t, user: pickStr(o, 'username', 'user', 'uniqueid', 'name') })
    }
    note(ctx, 'volgend'); return true
  }
  if (has(/loginhistory|login/)) {
    for (const o of objs) {
      const t = itemDate(o)
      if (Number.isNaN(t)) continue
      out.logins.push({
        t,
        device: pickStr(o, 'devicemodel', 'device', 'model'),
        system: pickStr(o, 'devicesystem', 'system', 'os', 'platform'),
        network: pickStr(o, 'networktype', 'network'),
        carrier: pickStr(o, 'carrier', 'operator'),
      })
    }
    note(ctx, 'inloggeschiedenis'); return true
  }
  if (has(/block/)) { out.blocked += objs.length; note(ctx, 'blokkades'); return true }
  if (has(/sendgift|giftsent|sentgift|giftsend/)) {
    for (const o of objs) {
      const t = itemDate(o)
      out.giftsSent.push({ t: Number.isNaN(t) ? 0 : t, amount: toNum(pick(o, 'giftamount', 'amount', 'coins', 'coinamount', 'price', 'diamonds')), user: pickStr(o, 'username', 'receiver', 'touser') })
    }
    note(ctx, 'cadeautjes'); return true
  }
  if (has(/buygift|recharge|coinpurchase|purchasecoin|buycoin/)) {
    for (const o of objs) {
      const t = itemDate(o)
      out.coinsBought.push({ t: Number.isNaN(t) ? 0 : t, amount: toNum(pick(o, 'coins', 'coinamount', 'giftamount', 'amount', 'price')) })
    }
    note(ctx, 'munten'); return true
  }
  if (has(/offtiktok|offplatform/)) {
    for (const o of objs) {
      const s = pickStr(o, 'source', 'company', 'name', 'advertiser')
      if (s) out.offTikTok.push(s)
    }
    note(ctx, 'activiteit buiten TikTok'); return true
  }
  if (has(/watchlive|livehistory/)) { out.liveWatched += objs.length; note(ctx, 'lives'); return true }
  if (has(/video|post/) && /videolist|postlist|videos|posts/.test(normKey(rawKey)) && !has(/deleted|draft|favorite|repost|live/)) {
    for (const o of objs) {
      const t = itemDate(o)
      if (Number.isNaN(t)) continue
      out.posts.push({ t, likes: toNum(pick(o, 'likes', 'likecount', 'likesreceived', 'diggcount', 'likesnumber')), link: itemLink(o) })
    }
    note(ctx, 'eigen video’s'); return true
  }
  return false
}

function readProfile(ctx: Ctx, o: Obj) {
  const out = ctx.out
  out.username ??= pickStr(o, 'username', 'uniqueid', 'handle')
  out.displayName ??= pickStr(o, 'displayname', 'nickname', 'name')
  out.bio ??= pickStr(o, 'biodescription', 'bio', 'signature', 'description')
  const f = pick(o, 'followercount', 'followers', 'fanscount')
  if (f !== undefined && out.profileFollowers === undefined) out.profileFollowers = toNum(f)
  const g = pick(o, 'followingcount', 'following')
  if (g !== undefined && out.profileFollowing === undefined && typeof g !== 'object') out.profileFollowing = toNum(g)
  const l = pick(o, 'likesreceived', 'totallikes', 'heartcount')
  if (l !== undefined && out.profileLikesReceived === undefined) out.profileLikesReceived = toNum(l)
  note(ctx, 'profiel')
}

function walk(ctx: Ctx, node: unknown, path: string, rawKey: string, depth: number) {
  if (depth > 12 || node === null || typeof node !== 'object') return
  if (Array.isArray(node)) {
    if (node.length === 0) return
    if (classify(ctx, path, rawKey, node)) return
    if (node.length < 5000) node.forEach((child) => walk(ctx, child, path, rawKey, depth + 1))
    return
  }
  const o = node as Obj
  const nk = normKey(rawKey)

  if (nk === 'profilemap' || (path.includes('profile') && pick(o, 'username') !== undefined && typeof pick(o, 'username') === 'string')) {
    readProfile(ctx, o)
  }

  // Live-geschiedenis is soms een map { "<id>": {...} } in plaats van een lijst
  if (/watchlive/.test(nk)) {
    const vals = Object.values(o)
    const looksLikeEntries = vals.length > 0 && vals.every((v) => isObj(v) && pick(v, 'watchtime', 'date', 'time', 'roomid', 'link', 'duration') !== undefined)
    if (looksLikeEntries) {
      ctx.out.liveWatched += vals.length
      note(ctx, 'lives')
      return
    }
  }

  for (const k in o) {
    const v = o[k]
    const childKey = normKey(k)
    const childPath = path ? `${path}/${childKey}` : childKey
    if (typeof v === 'string') {
      if (childKey === 'adinterestcategories' || childKey === 'adinterests' || childKey === 'interests') {
        const parts = v.split(/[|,]/).map((s) => s.trim()).filter((s) => s && !EMPTY.has(s.toLowerCase()))
        if (parts.length) { pushAll(ctx.out.adInterests, parts); note(ctx, 'advertentie-interesses') }
      }
      continue
    }
    walk(ctx, v, childPath, k, depth + 1)
  }
}

export function normalizeTree(root: unknown, format: Normalized['format'], into?: Normalized): Normalized {
  const out = into ?? emptyNormalized(format)
  walk({ out, claimed: new Set() }, root, '', '', 0)
  return out
}

export function finalize(out: Normalized): Normalized {
  const byT = (a: { t: number }, b: { t: number }) => a.t - b.t
  out.watch.sort(byT)
  out.likes.sort(byT)
  out.favorites.sort(byT)
  out.searches.sort(byT)
  out.shares.sort(byT)
  out.comments.sort(byT)
  out.following.sort(byT)
  out.followers.sort(byT)
  out.logins.sort(byT)
  out.dms.sort(byT)
  out.posts.sort(byT)
  out.adInterests = [...new Set(out.adInterests)]
  return out
}

// ---------------------------------------------------------------------------
// TXT-export: blokken "Sleutel: waarde" gescheiden door lege regels.

const DM_LINE = /^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(?:UTC\s+)?([^:]{1,60}):\s?(.*)$/

export function parseTxtFile(path: string, text: string): Obj {
  const lowerPath = path.toLowerCase()
  const tree: Obj = {}

  if (/direct|chat|message/.test(lowerPath)) {
    let chat = path.split('/').pop()?.replace(/\.txt$/i, '') ?? 'chat'
    const chats: Record<string, Obj[]> = {}
    for (const line of text.split(/\r?\n/)) {
      const header = line.match(/^(?:>+\s*)?chat\s*history\s*with\s*(.+?):?\s*$/i)
      if (header) { chat = header[1]; continue }
      const m = DM_LINE.exec(line.trim())
      if (m) (chats[chat] ??= []).push({ Date: m[1], From: m[2], Content: m[3] })
    }
    tree['ChatHistory'] = chats
    return tree
  }

  const items: Obj[] = []
  for (const block of text.split(/\r?\n\s*\r?\n/)) {
    const o: Obj = {}
    for (const line of block.split(/\r?\n/)) {
      const m = line.match(/^\s*([^:]{1,40}?):\s?(.*)$/)
      if (m) o[m[1].trim()] = m[2].trim()
    }
    if (Object.keys(o).length) items.push(o)
  }
  // Het bestandspad bepaalt wat voor lijst het is
  const key = path.replace(/\.txt$/i, '').split('/').map(normKey).join('/')
  tree[key] = items
  return tree
}
