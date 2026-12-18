import type { Normalized, TimedLink } from './types'
import { hashString, mulberry32, shuffle } from './rng'

export interface Period {
  key: string
  label: string
  from: number
  to: number
}

const DAY = 864e5
const SESSION_GAP = 10 * 60e3 // langer dan 10 minuten niks = nieuwe sessie
const MAX_VIEW_GAP = 3 * 60e3 // langer dan 3 min op één video? dan was je weg
const FALLBACK_VIEW = 25e3 // aanname voor de laatste video van een sessie
export const SWIPE_METERS = 0.08 // één veeg omhoog ≈ 8 cm duimwerk
export const EURO_PER_COIN = 0.011

/** Lokaal dagnummer (houdt rekening met zomertijd). */
export function dayIndex(t: number): number {
  return Math.floor((t - new Date(t).getTimezoneOffset() * 60e3) / DAY)
}
export function dayStart(idx: number): number {
  const approx = idx * DAY
  return approx + new Date(approx).getTimezoneOffset() * 60e3
}

function countBy<T>(items: T[], key: (x: T) => string | undefined): Map<string, number> {
  const m = new Map<string, number>()
  for (const it of items) {
    const k = key(it)
    if (k) m.set(k, (m.get(k) ?? 0) + 1)
  }
  return m
}

function topEntries(m: Map<string, number>, n: number) {
  return [...m.entries()].sort((a, b) => b[1] - a[1]).slice(0, n)
}

function busiestDay(ts: number[]) {
  if (!ts.length) return null
  const m = new Map<number, number>()
  for (const t of ts) {
    const d = dayIndex(t)
    m.set(d, (m.get(d) ?? 0) + 1)
  }
  let best = -1
  let bestN = 0
  for (const [d, n] of m) if (n > bestN) { best = d; bestN = n }
  return { date: dayStart(best), count: bestN, days: m.size }
}

// ---------------------------------------------------------------------------

export function availablePeriods(n: Normalized): Period[] {
  const all = [n.watch, n.likes, n.searches, n.comments, n.shares, n.dms, n.logins].flat() as { t: number }[]
  if (!all.length) return [{ key: 'all', label: 'Alles', from: 0, to: Infinity }]
  let min = Infinity
  let max = -Infinity
  const perYear = new Map<number, number>()
  for (const { t } of all) {
    if (t < min) min = t
    if (t > max) max = t
    const y = new Date(t).getFullYear()
    perYear.set(y, (perYear.get(y) ?? 0) + 1)
  }
  const periods: Period[] = [{ key: 'all', label: 'Alles', from: min, to: max + 1 }]
  const years = [...perYear.entries()].filter(([, c]) => c >= 50).map(([y]) => y).sort((a, b) => b - a)
  if (years.length > 1) {
    for (const y of years) {
      periods.push({ key: String(y), label: String(y), from: new Date(y, 0, 1).getTime(), to: new Date(y + 1, 0, 1).getTime() })
    }
  }
  return periods
}

const inRange = <T extends { t: number }>(arr: T[], p: Period) => arr.filter((x) => x.t >= p.from && x.t < p.to)

// ---------------------------------------------------------------------------

export interface WatchStats {
  count: number
  days: number
  activeDays: number
  perDay: number
  minutes: number
  minutesPerDay: number
  hours: number[]
  weekdays: number[]
  peakHour: number
  nightCount: number
  nightShare: number
  latestNight: { t: number; minutes: number } | null
  busiestDay: { date: number; count: number } | null
  longestSession: { start: number; end: number; count: number; minutes: number } | null
  sessions: number
  avgSessionMinutes: number
  streak: { days: number; from: number; to: number }
  rewatch: { videos: number; views: number; top: { link: string; count: number }[] }
  thumbMeters: number
  first: number
  last: number
  months: { label: string; count: number }[]
}

function watchStats(list: TimedLink[], p: Period): WatchStats | null {
  if (!list.length) return null
  const hours = new Array(24).fill(0)
  const weekdays = new Array(7).fill(0)
  let nightCount = 0
  let latestNight: WatchStats['latestNight'] = null
  let ms = 0
  let sessions = 0
  let sessStart = list[0].t
  let sessCount = 0
  let sessMs = 0
  let best: WatchStats['longestSession'] = null
  const dayCounts = new Map<number, number>()
  const linkCounts = new Map<string, number>()
  const monthCounts = new Map<string, number>()

  const closeSession = (endT: number) => {
    sessions++
    const minutes = sessMs / 60e3
    if (!best || minutes > best.minutes) best = { start: sessStart, end: endT, count: sessCount, minutes }
  }

  for (let i = 0; i < list.length; i++) {
    const { t, link } = list[i]
    const d = new Date(t)
    const h = d.getHours()
    hours[h]++
    weekdays[(d.getDay() + 6) % 7]++
    if (h < 5) {
      nightCount++
      const mins = h * 60 + d.getMinutes()
      if (!latestNight || mins > latestNight.minutes) latestNight = { t, minutes: mins }
    }
    const di = dayIndex(t)
    dayCounts.set(di, (dayCounts.get(di) ?? 0) + 1)
    const mk = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
    monthCounts.set(mk, (monthCounts.get(mk) ?? 0) + 1)
    if (link) linkCounts.set(link, (linkCounts.get(link) ?? 0) + 1)

    const next = list[i + 1]
    const gap = next ? next.t - t : Infinity
    const viewMs = gap <= MAX_VIEW_GAP ? gap : FALLBACK_VIEW
    ms += viewMs
    sessCount++
    sessMs += viewMs
    if (gap > SESSION_GAP) {
      closeSession(t + FALLBACK_VIEW)
      if (next) { sessStart = next.t; sessCount = 0; sessMs = 0 }
    }
  }

  // Langste reeks opeenvolgende dagen
  const dayKeys = [...dayCounts.keys()].sort((a, b) => a - b)
  let streak = { days: 1, from: dayKeys[0], to: dayKeys[0] }
  let runStart = dayKeys[0]
  for (let i = 1; i < dayKeys.length; i++) {
    if (dayKeys[i] !== dayKeys[i - 1] + 1) runStart = dayKeys[i]
    const len = dayKeys[i] - runStart + 1
    if (len > streak.days) streak = { days: len, from: runStart, to: dayKeys[i] }
  }

  let bestDay: WatchStats['busiestDay'] = null
  for (const [d, n] of dayCounts) if (!bestDay || n > bestDay.count) bestDay = { date: dayStart(d), count: n }

  const rewatched = [...linkCounts.entries()].filter(([, c]) => c > 1)
  const first = list[0].t
  const last = list[list.length - 1].t
  const spanStart = Math.max(p.from, first)
  const spanEnd = Math.min(p.to, last)
  const days = Math.max(1, Math.round((dayIndex(spanEnd) - dayIndex(spanStart)) + 1))
  const minutes = ms / 60e3
  const peakHour = hours.indexOf(Math.max(...hours))

  const months = [...monthCounts.entries()].sort((a, b) => (a[0] < b[0] ? -1 : 1)).map(([k, count]) => {
    const [y, m] = k.split('-').map(Number)
    return { label: new Date(y, m - 1, 1).toLocaleDateString('nl-NL', { month: 'short' }).replace('.', ''), count }
  })

  return {
    count: list.length,
    days,
    activeDays: dayCounts.size,
    perDay: list.length / days,
    minutes,
    minutesPerDay: minutes / days,
    hours,
    weekdays,
    peakHour,
    nightCount,
    nightShare: nightCount / list.length,
    latestNight,
    busiestDay: bestDay,
    longestSession: best,
    sessions,
    avgSessionMinutes: minutes / Math.max(1, sessions),
    streak: { days: streak.days, from: dayStart(streak.from), to: dayStart(streak.to) },
    rewatch: {
      videos: rewatched.length,
      views: rewatched.reduce((a, [, c]) => a + c, 0),
      top: rewatched.sort((a, b) => b[1] - a[1]).slice(0, 5).map(([link, count]) => ({ link, count })),
    },
    thumbMeters: list.length * SWIPE_METERS,
    first,
    last,
    months,
  }
}

// ---------------------------------------------------------------------------

const EMOJI_RE = /\p{Extended_Pictographic}(?:\uFE0F|\u200D\p{Extended_Pictographic})*/gu
const LAUGH_RE = /(ha){2,}|hah|hihi|\blol\b|lmao|😂|🤣|😭/i

export interface Stats {
  period: Period
  days: number
  profile: { username?: string; displayName?: string; bio?: string }
  watch: WatchStats | null
  likes: null | { count: number; viewsPerLike: number | null; perDay: number; busiestDay: { date: number; count: number } | null; nightCount: number }
  favorites: null | { count: number; sounds: number; effects: number; hashtags: number }
  searches: null | {
    count: number
    unique: number
    top: { term: string; count: number }[]
    night: { t: number; term: string }[]
    longest: string
    all: { t: number; term: string }[]
  }
  comments: null | {
    count: number
    avgLen: number
    longest: string
    samples: string[]
    emojiTop: { e: string; count: number }[]
    emojiTotal: number
    caps: number
    laugh: number
    lowercaseStart: number
    nightCount: number
    questions: number
    oneWord: number
  }
  shares: null | { count: number; methods: { label: string; count: number }[]; perWeek: number }
  dms: null | {
    total: number
    chats: number
    mine: number
    theirs: number
    topChats: { chat: string; count: number; mine: number }[]
    linksSent: number
    busiestDay: { date: number; count: number } | null
    nightCount: number
  }
  social: null | { following: number; followers: number; spree: { date: number; count: number } | null; recentFollows: number }
  posts: null | { count: number; totalLikes: number; avg: number; best: { likes: number; link?: string; t: number }; zero: number; likesReceivedProfile?: number }
  money: null | { coinsSent: number; gifts: number; coinsBought: number; euro: number; topReceiver?: string }
  live: number
  ads: { interests: string[]; offTikTok: { source: string; count: number }[] }
  devices: null | { logins: number; devices: { name: string; count: number }[]; wifiShare: number; mobileShare: number; carriers: string[] }
  blocked: number
  totals: { events: number }
}

function shareMethodLabel(m?: string): string {
  const s = (m ?? '').toLowerCase()
  if (/chat|merge|dm|message|im\b/.test(s)) return 'TikTok-DM'
  if (/whatsapp/.test(s)) return 'WhatsApp'
  if (/copy|link/.test(s)) return 'Link gekopieerd'
  if (/insta/.test(s)) return 'Instagram'
  if (/snap/.test(s)) return 'Snapchat'
  if (/sms|text/.test(s)) return 'SMS'
  if (/download|save/.test(s)) return 'Gedownload'
  return m ? m : 'Onbekend kanaal'
}

export function computeStats(n: Normalized, p: Period): Stats {
  const rng = mulberry32(hashString((n.username ?? 'anon') + p.key))
  const watch = inRange(n.watch, p)
  const likes = inRange(n.likes, p)
  const favorites = inRange(n.favorites, p)
  const searches = inRange(n.searches, p)
  const comments = inRange(n.comments, p)
  const shares = inRange(n.shares, p)
  const dms = inRange(n.dms, p)
  const logins = inRange(n.logins, p)
  const posts = inRange(n.posts, p)

  const ws = watchStats(watch, p)
  const allTimed = [watch, likes, searches, comments, shares, dms, logins].flat() as { t: number }[]
  let first = Infinity
  let last = -Infinity
  for (const { t } of allTimed) { if (t < first) first = t; if (t > last) last = t }
  const days = allTimed.length ? Math.max(1, dayIndex(Math.min(last, p.to)) - dayIndex(Math.max(first, p.from)) + 1) : 1

  // Likes
  const likeStats: Stats['likes'] = likes.length
    ? {
        count: likes.length,
        viewsPerLike: ws ? ws.count / likes.length : null,
        perDay: likes.length / days,
        busiestDay: busiestDay(likes.map((l) => l.t)),
        nightCount: likes.filter((l) => new Date(l.t).getHours() < 5).length,
      }
    : null

  // Zoekopdrachten
  let searchStats: Stats['searches'] = null
  if (searches.length) {
    const counts = countBy(searches, (s) => s.term.toLowerCase().replace(/\s+/g, ' ').trim())
    searchStats = {
      count: searches.length,
      unique: counts.size,
      top: topEntries(counts, 10).map(([term, count]) => ({ term, count })),
      night: searches.filter((s) => new Date(s.t).getHours() < 5),
      longest: searches.reduce((a, b) => (b.term.length > a.length ? b.term : a), ''),
      all: searches,
    }
  }

  // Reacties
  let commentStats: Stats['comments'] = null
  if (comments.length) {
    const emoji = new Map<string, number>()
    let emojiTotal = 0
    let caps = 0, laugh = 0, lower = 0, night = 0, questions = 0, oneWord = 0, totalLen = 0
    let longest = ''
    for (const c of comments) {
      const text = c.text
      totalLen += text.length
      if (text.length > longest.length) longest = text
      for (const m of text.match(EMOJI_RE) ?? []) { emoji.set(m, (emoji.get(m) ?? 0) + 1); emojiTotal++ }
      const letters = text.replace(/[^A-Za-zÀ-ÿ]/g, '')
      if (letters.length >= 4 && letters === letters.toUpperCase()) caps++
      if (LAUGH_RE.test(text)) laugh++
      if (/^[a-zà-ÿ]/.test(text)) lower++
      if (text.includes('?')) questions++
      if (!/\s/.test(text.trim())) oneWord++
      if (new Date(c.t).getHours() < 5) night++
    }
    // Voorbeelden: liefst uniek, kort genoeg om op een briefje te passen, en niet alleen tags
    const pool = [...new Set(comments.map((c) => c.text.trim()))].filter((t) => t.length <= 140 && !/^@\S+$/.test(t))
    commentStats = {
      count: comments.length,
      avgLen: totalLen / comments.length,
      longest,
      samples: shuffle(rng, pool).slice(0, 14),
      emojiTop: topEntries(emoji, 5).map(([e, count]) => ({ e, count })),
      emojiTotal,
      caps,
      laugh,
      lowercaseStart: lower,
      nightCount: night,
      questions,
      oneWord,
    }
  }

  // Delen
  const shareStats: Stats['shares'] = shares.length
    ? {
        count: shares.length,
        methods: topEntries(countBy(shares, (s) => shareMethodLabel(s.method)), 5).map(([label, count]) => ({ label, count })),
        perWeek: shares.length / Math.max(1, days / 7),
      }
    : null

  // DM's
  let dmStats: Stats['dms'] = null
  if (dms.length) {
    const uname = n.username?.toLowerCase()
    let me = uname && dms.some((d) => d.from?.toLowerCase() === uname) ? uname : undefined
    if (!me) {
      // Wie in de meeste gesprekken praat, ben jij
      const chatsPerSender = new Map<string, Set<string>>()
      for (const d of dms) if (d.from) {
        const k = d.from.toLowerCase()
        if (!chatsPerSender.has(k)) chatsPerSender.set(k, new Set())
        chatsPerSender.get(k)!.add(d.chat)
      }
      me = [...chatsPerSender.entries()].sort((a, b) => b[1].size - a[1].size)[0]?.[0]
    }
    const perChat = new Map<string, { count: number; mine: number }>()
    let mine = 0, links = 0, night = 0
    for (const d of dms) {
      const isMe = !!me && d.from?.toLowerCase() === me
      const pc = perChat.get(d.chat) ?? { count: 0, mine: 0 }
      pc.count++
      if (isMe) { pc.mine++; mine++; if (d.text && /tiktok/.test(d.text)) links++ }
      perChat.set(d.chat, pc)
      if (new Date(d.t).getHours() < 5) night++
    }
    dmStats = {
      total: dms.length,
      chats: perChat.size,
      mine,
      theirs: dms.length - mine,
      topChats: [...perChat.entries()].sort((a, b) => b[1].count - a[1].count).slice(0, 5).map(([chat, v]) => ({ chat, ...v })),
      linksSent: links,
      busiestDay: busiestDay(dms.map((d) => d.t)),
      nightCount: night,
    }
  }

  // Volgen (lijsten zijn een momentopname, dus niet gefilterd op periode)
  const followingCount = n.following.length || n.profileFollowing || 0
  const followerCount = n.followers.length || n.profileFollowers || 0
  const followsInPeriod = inRange(n.following, p)
  const social: Stats['social'] = followingCount || followerCount
    ? {
        following: followingCount,
        followers: followerCount,
        spree: busiestDay(followsInPeriod.map((f) => f.t)),
        recentFollows: followsInPeriod.length,
      }
    : null

  // Eigen posts
  let postStats: Stats['posts'] = null
  if (posts.length) {
    const total = posts.reduce((a, b) => a + b.likes, 0)
    const best = posts.reduce((a, b) => (b.likes > a.likes ? b : a), posts[0])
    postStats = { count: posts.length, totalLikes: total, avg: total / posts.length, best, zero: posts.filter((x) => x.likes === 0).length, likesReceivedProfile: n.profileLikesReceived }
  }

  // Geld
  const gifts = n.giftsSent.filter((g) => !g.t || (g.t >= p.from && g.t < p.to))
  const bought = n.coinsBought.filter((g) => !g.t || (g.t >= p.from && g.t < p.to))
  const coinsSent = gifts.reduce((a, b) => a + b.amount, 0)
  const coinsBought = bought.reduce((a, b) => a + b.amount, 0)
  const money: Stats['money'] = gifts.length || bought.length
    ? {
        coinsSent,
        gifts: gifts.length,
        coinsBought,
        euro: Math.max(coinsSent, coinsBought) * EURO_PER_COIN,
        topReceiver: topEntries(countBy(gifts, (g) => g.user), 1)[0]?.[0],
      }
    : null

  // Apparaten
  let devices: Stats['devices'] = null
  if (logins.length) {
    let wifi = 0, mobile = 0
    for (const l of logins) {
      const net = (l.network ?? '').toLowerCase()
      if (/wi-?fi|wlan/.test(net)) wifi++
      else if (/[2345]g|lte|cell|mobile|wwan/.test(net)) mobile++
    }
    devices = {
      logins: logins.length,
      devices: topEntries(countBy(logins, (l) => l.device), 4).map(([name, count]) => ({ name, count })),
      wifiShare: wifi / logins.length,
      mobileShare: mobile / logins.length,
      carriers: [...new Set(logins.map((l) => l.carrier).filter((c): c is string => !!c))].slice(0, 4),
    }
  }

  return {
    period: p,
    days,
    profile: { username: n.username, displayName: n.displayName, bio: n.bio },
    watch: ws,
    likes: likeStats,
    favorites: favorites.length || n.favoriteSounds || n.favoriteEffects
      ? { count: favorites.length, sounds: n.favoriteSounds, effects: n.favoriteEffects, hashtags: n.favoriteHashtags }
      : null,
    searches: searchStats,
    comments: commentStats,
    shares: shareStats,
    dms: dmStats,
    social,
    posts: postStats,
    money,
    live: n.liveWatched,
    ads: { interests: n.adInterests.slice(0, 24), offTikTok: topEntries(countBy(n.offTikTok.map((s) => ({ s })), (x) => x.s), 6).map(([source, count]) => ({ source, count })) },
    devices,
    blocked: n.blocked,
    totals: { events: allTimed.length },
  }
}
