// Genereert een nep-export in het échte TikTok-JSON-formaat, zodat de demo
// door exact dezelfde parser gaat als echte data.

import { mulberry32, pickOne, type Rng } from './rng'

const SEARCHES_DAY = [
  'pasta recept makkelijk', 'airfryer recepten', 'gym schema beginner', 'hoe word ik productief',
  'glow up tips', 'dubai chocolade', 'outfit inspo herfst', 'goedkope vakantie', 'kattenvideos',
  'max verstappen', 'studie tips tentamen', 'hoe krijg ik een sixpack in 1 week', 'rizz tips',
  'aesthetic kamer', 'labubu', 'date ideeën', 'hoe stop ik met scrollen', 'wat is brainrot',
  'nieuwe sneakers', 'crypto uitleg', 'how to get rich fast', 'is mijn kat boos op mij',
  'pasta recept makkelijk', 'gym schema beginner', 'dubai chocolade', 'kattenvideos', 'rizz tips',
  'skincare routine', 'goedkope boodschappen', 'minecraft', 'voetbal highlights', 'hoe leer ik koken',
]
const SEARCHES_NIGHT = [
  'waarom ben ik altijd moe', 'bestaan aliens', 'hoe lang kan je zonder slaap',
  'is het normaal om om 3 uur wakker te zijn', 'hoe krijg ik mijn ex terug', 'wat als de maan verdwijnt',
  'asmr slapen', 'kan je dood gaan van te weinig slaap', 'waarom voel ik me zo raar',
]
const COMMENTS = [
  'hahahaha dit ben ik 😭', '💀💀💀', 'NIET NORMAAL', 'wie kijkt dit in 2026', 'eerste',
  'dit is zo relatable', 'ik ga dit vanavond proberen', 'waarom is dit zo grappig 😭😭',
  'nee want waarom', 'deel 2??', 'dit liedje zit nu in mijn hoofd', 'w', 'ratio',
  'ik moet slapen maar ja', 'dit is echt mijn moeder', 'hoezo heeft dit maar 12 likes', 'help 😭',
  'HAHAHAHAHA', 'ik ben dood 💀', 'iemand anders ook hier om 3 uur?', 'zo waar', 'ik voel me aangevallen',
  'dit algoritme kent mij te goed', 'stop met mij zo goed beschrijven', 'oke maar het recept??',
  'waarom zag ik dit pas nu', 'mijn fyp is echt raar vandaag', 'goedemorgen aan iedereen behalve degene die dit maakte',
]
const CHATS = ['sanne.xo', 'bram_vd', 'jessy04', 'groepje 🔥', 'mams']
const DM_REPLIES = ['hahahaha', '😭😭', 'dit ben jij', 'kijk dit', 'nee 💀', 'ik ga slapen', 'waarom stuur je dit om 2 uur', 'HAHA', 'oke maar wtf', 'ik kan niet meer']
const OFF = ['Bol', 'Thuisbezorgd', 'Zalando', 'Albert Heijn', 'Bol', 'Thuisbezorgd', 'Thuisbezorgd', 'Coolblue', 'Shein', 'Temu', 'Temu']
const INTERESTS = ['Eten & drinken', 'Gaming', 'Beauty & persoonlijke verzorging', 'Huisdieren', 'Mode', 'Fitness', 'Reizen', 'Snacks', 'Financiën', 'Relaties']

function fmt(d: Date): string {
  // We genereren lokale "bedoelde" tijden en schrijven ze als UTC, net als TikTok.
  return d.toISOString().slice(0, 19).replace('T', ' ')
}

function vid(rng: Rng): string {
  let id = '7'
  for (let i = 0; i < 18; i++) id += Math.floor(rng() * 10)
  return `https://www.tiktokv.com/share/video/${id}/`
}

function weightedHour(rng: Rng): number {
  // Typische dag: ochtend in bed, pauzes, avond, en té laat
  const weights = [5, 3, 2, 1, 0.4, 0.2, 0.6, 3, 2, 1, 1, 1.4, 3, 2, 1.4, 1.6, 2.4, 2.4, 2, 2.6, 3.8, 5, 6, 6.5]
  const sum = weights.reduce((a, b) => a + b, 0)
  let r = rng() * sum
  for (let h = 0; h < 24; h++) {
    r -= weights[h]
    if (r <= 0) return h
  }
  return 22
}

export function makeDemoExport(seed: number): unknown {
  const rng = mulberry32(seed)
  const start = new Date(2025, 10, 20)
  const end = new Date(2026, 11, 15)

  const watch: { Date: string; Link: string }[] = []
  const likes: { date: string; link: string }[] = []
  const favs: { Date: string; Link: string }[] = []
  const shares: { Date: string; SharedContent: string; Link: string; Method: string }[] = []
  const searches: { Date: string; SearchTerm: string }[] = []
  const comments: { Date: string; Comment: string }[] = []
  const chats: Record<string, { Date: string; From: string; Content: string }[]> = {}
  const logins: Record<string, string>[] = []

  const obsession = vid(rng) // die ene video die je blijft kijken
  const comfort = Array.from({ length: 30 }, () => vid(rng))
  const me = 'demo.scroller'

  for (let day = new Date(start); day <= end; day.setDate(day.getDate() + 1)) {
    const dow = day.getDay()
    const doom = rng() < 0.06 // af en toe een complete instorting
    const sessions = 3 + Math.floor(rng() * 5) + (dow === 0 || dow === 6 ? 2 : 0) + (doom ? 6 : 0)
    if (rng() < 0.02) continue // heel soms een dag zonder (op vakantie zonder wifi)

    logins.push({
      Date: fmt(new Date(day.getFullYear(), day.getMonth(), day.getDate(), 7, Math.floor(rng() * 59))),
      IP: '0.0.0.0',
      DeviceModel: rng() < 0.9 ? 'iPhone 15 Pro' : 'iPad Air',
      DeviceSystem: 'iOS 18.2',
      NetworkType: rng() < 0.62 ? 'Wi-Fi' : rng() < 0.5 ? '4G' : '5G',
      Carrier: rng() < 0.7 ? 'KPN' : 'Odido',
    })

    for (let s = 0; s < sessions; s++) {
      const hour = weightedHour(rng)
      let t = new Date(day.getFullYear(), day.getMonth(), day.getDate(), hour, Math.floor(rng() * 60), Math.floor(rng() * 60)).getTime()
      const len = Math.max(3, Math.round(-Math.log(1 - rng()) * (doom ? 120 : 34)))
      for (let v = 0; v < len; v++) {
        const r = rng()
        const link = r < 0.0004 ? obsession : r < 0.004 ? pickOne(rng, comfort) : vid(rng)
        const d = new Date(t)
        watch.push({ Date: fmt(d), Link: link })
        if (rng() < 0.16) likes.push({ date: fmt(new Date(t + 4000)), link })
        if (rng() < 0.012) favs.push({ Date: fmt(new Date(t + 6000)), Link: link })
        if (rng() < 0.0075) {
          const roll = rng()
          const method = roll < 0.6 ? 'chat_merge' : roll < 0.82 ? 'whatsapp' : roll < 0.95 ? 'copy' : 'instagram'
          shares.push({ Date: fmt(new Date(t + 8000)), SharedContent: 'video', Link: link, Method: method })
          if (method === 'chat_merge') {
            const chat = rng() < 0.45 ? CHATS[0] : pickOne(rng, CHATS)
            ;(chats[chat] ??= []).push({ Date: fmt(new Date(t + 9000)), From: me, Content: link })
            if (rng() < 0.55) chats[chat].push({ Date: fmt(new Date(t + 60000 + rng() * 3e6)), From: chat, Content: pickOne(rng, DM_REPLIES) })
          }
        }
        if (rng() < 0.0016) comments.push({ Date: fmt(new Date(t + 12000)), Comment: pickOne(rng, COMMENTS) })
        t += 6000 + Math.floor(rng() * rng() * 70000)
      }
      if (rng() < 0.35) {
        const night = hour < 5
        searches.push({ Date: fmt(new Date(t)), SearchTerm: night ? pickOne(rng, SEARCHES_NIGHT) : pickOne(rng, SEARCHES_DAY) })
      }
    }
  }

  // Een paar losse gesprekken die niet alleen uit links bestaan
  for (const chat of CHATS) {
    const n = 20 + Math.floor(rng() * 60)
    for (let i = 0; i < n; i++) {
      const t = start.getTime() + rng() * (end.getTime() - start.getTime())
      ;(chats[chat] ??= []).push({ Date: fmt(new Date(t)), From: rng() < 0.6 ? me : chat, Content: pickOne(rng, DM_REPLIES) })
    }
  }

  const since = new Date(2022, 0, 1).getTime()
  const randomDate = () => fmt(new Date(since + rng() * (end.getTime() - since)))
  const following = Array.from({ length: 612 }, () => ({ Date: randomDate(), UserName: `account_${Math.floor(rng() * 1e6)}` }))
  const followers = Array.from({ length: 48 }, () => ({ Date: randomDate(), UserName: `fan_${Math.floor(rng() * 1e6)}` }))

  const postLikes = [3, 12, 0, 41, 7, 2, 1, 389, 5, 9, 4]
  const posts = postLikes.map((l, i) => ({
    Date: fmt(new Date(2026, i, 3 + i, 19, 12)),
    Link: vid(rng),
    Likes: String(l),
  }))

  const chatHistory: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(chats)) chatHistory[`Chat History with ${k}:`] = v

  return {
    Activity: {
      'Video Browsing History': { VideoList: watch },
      'Like List': { ItemFavoriteList: likes },
      'Favorite Videos': { FavoriteVideoList: favs },
      'Favorite Sounds': { FavoriteSoundList: Array.from({ length: 23 }, () => ({ Date: fmt(new Date(2026, 3, 2)), Link: 'https://www.tiktok.com/music/x' })) },
      'Favorite Effects': { FavoriteEffectsList: Array.from({ length: 4 }, () => ({ Date: fmt(new Date(2026, 3, 2)), EffectLink: '' })) },
      'Search History': { SearchList: searches },
      'Share History': { ShareHistoryList: shares },
      'Following List': { Following: following },
      'Follower List': { FansList: followers },
      'Login History': { LoginHistoryList: logins },
      'Purchase History': {
        SendGifts: { SendGifts: [1, 5, 99, 1, 30, 1, 1, 199].map((a, i) => ({ Date: fmt(new Date(2026, 1 + i, 14, 23, 40)), GiftAmount: String(a), UserName: 'live_streamer_xx' })) },
        BuyGifts: { BuyGifts: [{ Date: fmt(new Date(2026, 1, 14, 23, 31)), Price: '70' }, { Date: fmt(new Date(2026, 6, 2, 1, 12)), Price: '350' }] },
      },
    },
    Comment: { Comments: { CommentsList: comments } },
    'Direct Messages': { 'Chat History': { ChatHistory: chatHistory } },
    Profile: {
      'Profile Information': {
        ProfileMap: {
          userName: me,
          displayName: 'Demo 🌙',
          bioDescription: 'niet lezen 🙈 | 18 | slaap is voor zwakkelingen',
          likesReceived: '473',
        },
      },
    },
    Video: { Videos: { VideoList: posts } },
    'Tiktok Live': { 'Watch Live History': { WatchLiveMap: Object.fromEntries(Array.from({ length: 37 }, (_, i) => [String(1000 + i), { WatchTime: fmt(new Date(2026, i % 12, 5, 23, 10)), Link: '' }])) } },
    'Ads and data': {
      'Ad Interests': { AdInterestCategories: INTERESTS.join('|') },
      'Off TikTok Activity': { OffTikTokActivityDataList: OFF.map((s) => ({ TimeStamp: fmt(new Date(2026, 5, 1)), Source: s, Event: 'Purchase' })) },
    },
    'App Settings': { 'Block List': { BlockList: [{ Date: fmt(new Date(2026, 2, 3)), UserName: 'ex_account' }] } },
  }
}
