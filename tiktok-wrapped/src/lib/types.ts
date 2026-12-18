// Genormaliseerde vorm van een TikTok-data-export, los van welke exportversie
// (JSON oud/nieuw of TXT) de gebruiker aanlevert.

export interface TimedLink {
  t: number // epoch ms (UTC)
  link?: string
}

export interface Search {
  t: number
  term: string
}

export interface Share {
  t: number
  method?: string
  content?: string
  link?: string
}

export interface Comment {
  t: number
  text: string
}

export interface Follow {
  t: number
  user?: string
}

export interface Login {
  t: number
  device?: string
  system?: string
  network?: string
  carrier?: string
}

export interface DM {
  chat: string
  t: number
  from?: string
  text?: string
}

export interface Post {
  t: number
  likes: number
  link?: string
}

export interface Gift {
  t: number
  amount: number
  user?: string
}

export interface Normalized {
  username?: string
  displayName?: string
  bio?: string
  profileFollowers?: number
  profileFollowing?: number
  profileLikesReceived?: number

  watch: TimedLink[]
  likes: TimedLink[]
  favorites: TimedLink[]
  favoriteSounds: number
  favoriteEffects: number
  favoriteHashtags: number
  searches: Search[]
  shares: Share[]
  comments: Comment[]
  following: Follow[]
  followers: Follow[]
  logins: Login[]
  dms: DM[]
  posts: Post[]
  liveWatched: number
  giftsSent: Gift[]
  coinsBought: Gift[]
  adInterests: string[]
  offTikTok: string[]
  blocked: number

  // Welke bronnen we herkend hebben (voor debug/feedback in de UI)
  found: string[]
  format: 'json' | 'txt' | 'demo'
}

export function emptyNormalized(format: Normalized['format']): Normalized {
  return {
    watch: [],
    likes: [],
    favorites: [],
    favoriteSounds: 0,
    favoriteEffects: 0,
    favoriteHashtags: 0,
    searches: [],
    shares: [],
    comments: [],
    following: [],
    followers: [],
    logins: [],
    dms: [],
    posts: [],
    liveWatched: 0,
    giftsSent: [],
    coinsBought: [],
    adInterests: [],
    offTikTok: [],
    blocked: 0,
    found: [],
    format,
  }
}

export type WorkerRequest =
  | { type: 'files'; files: File[] }
  | { type: 'demo'; seed: number }

export type WorkerResponse =
  | { type: 'progress'; step: string }
  | { type: 'done'; data: Normalized }
  | { type: 'error'; message: string }
