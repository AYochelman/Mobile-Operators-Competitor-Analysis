import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../lib/api'
import { carrierLabel } from '../data/carrierLabels'
import { CARRIER_LOGOS, getCarrierColor } from '../components/moca/carrierMeta'
import { CARRIER_HOME_URLS } from '../data/carrierHomeUrls'
import { getCountriesForAbroadPlan } from '../data/abroadCountries'
import { destKey } from '../data/destI18n'
import { getAppsForPlan } from '../data/abroadApps'
import { SITE_ORIGIN } from '../data/siteOrigin'
import BoltMark from '../components/BoltMark'
import { useAuth } from '../hooks/useAuth'
import CookieBanner from '../components/CookieBanner'
import { miniMarkup } from '../lib/miniMarkup'

// Bill check tab: its own chunk (upload, image resizing, result cards).
const BillCheck = lazy(() => import('../components/mobile/BillCheck'))

/* ════════════════════════════════════════════════════════════════════════
   MOCA Mobile — public B2C domestic-plans comparison page (route: /mobile-deals)
   The domestic twin of /esim-deals: a free, no-login consumer tool comparing
   the official rate-card plans of all 10 Israeli carriers, plus their roaming
   packages and content services. Click-out goes straight to the carrier's own
   site (no affiliate programs exist for domestic carriers) with an anonymous
   carrier_click beacon. HE default + EN, mobile-first, all CSS scoped under
   #mobile-app. Data: /api/mobile/compare (normalized server-side) +
   /api/abroad-plans + /api/content-plans.
   ════════════════════════════════════════════════════════════════════════ */

const fmtNum = (n) => {
  if (n == null) return ''
  const r = Math.round(n * 100) / 100
  return Number.isInteger(r) ? String(r) : r.toFixed(2).replace(/0$/, '')
}


// Visually hidden but announced by screen readers (live regions / extra context)
const SR = { position: 'absolute', width: 1, height: 1, overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }

// Version of the reminder consent wording; stored server-side with each signup.
const CONSENT_TEXT_VERSION = '2026-09-11'

// Accessible dialog behaviour shared by the modals: move focus into the dialog
// on open, keep Tab inside it, close on Escape, and return focus to the element
// that opened it (WCAG 2.4.3 / 4.1.2).
function useDialogFocus(ref, onClose) {
  useEffect(() => {
    const prev = document.activeElement
    const el = ref.current
    if (el) el.focus({ preventScroll: true })
    const onKey = (e) => {
      if (e.key === 'Escape') { onClose(); return }
      if (e.key !== 'Tab' || !el) return
      const f = el.querySelectorAll('button:not([disabled]),[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')
      if (!f.length) return
      const first = f[0], last = f[f.length - 1]
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
    }
    window.addEventListener('keydown', onKey)
    return () => { window.removeEventListener('keydown', onKey); if (prev && prev.focus) prev.focus({ preventScroll: true }) }
  }, [ref, onClose])
}

const T = {
  he: {
    dir: 'rtl', other: 'EN', otherLang: 'en',
    brandTag: 'השוואת חבילות סלולר',
    heroTitle: 'כמה עולה חבילת סלולר היום?',
    heroSub: 'השוואת מחירים חינמית של חבילות הסלולר בישראל, בלי הרשמה. כל 10 המפעילים, מחירים שנאספים מאתרי המפעילים פעמיים ביום.',
    updated: 'המחירים עודכנו',
    billCtaQ: 'החשבון גבוה מדי?', billCtaGo: 'לחצו לבדיקה',
    tabs: [
      { v: 'domestic', l: 'סלולר בישראל' },
      { v: 'roaming', l: 'חבילות לחו"ל' },
      { v: 'content', l: 'שירותים נוספים' },
      { v: 'coverage', l: 'בדיקת כיסוי' },
    ],
    cov: {
      title: 'בדיקת כיסוי לפי כתובת',
      sub: 'הקלידו כתובת וראו אילו מפעילים מגיעים אליה ובאיזה דור (5G, 4G). לפני שעוברים מפעיל, כדאי לבדוק את הבית ואת העבודה.',
      label: 'כתובת',
      placeholder: 'רחוב, מספר, עיר',
      check: 'בדיקה',
      locate: 'המיקום שלי',
      examples: 'לדוגמה:',
      ex: ['דיזנגוף 50, תל אביב', 'מצפה רמון', 'קריית שמונה'],
      checking: 'בודקים כיסוי…',
      checkedFor: 'נבדק עבור',
      map: 'הצגה במפה',
      status: { covered: 'יש כיסוי', fringe: 'כיסוי בשוליים', likely_none: 'כנראה אין כיסוי', no_data: 'אין מספיק נתונים', host_unknown: 'אין מידע' },
      level: { strong: 'חזק', ok: 'סביר', fringe: 'בשוליים', not_seen: 'לא נמצא' },
      own: 'רשת עצמאית',
      on: 'על רשת {net}',
      choice: 'על רשת {nets}, לבחירה בהצטרפות', or: ' או ',
      unknown: 'המפעיל לא פרסם על איזו רשת הוא פועל, לכן אין לנו הערכה',
      nearest: 'אתר קרוב: {d}',
      m: '{n} מ׳', km: '{n} ק״מ',
      shared: 'פרטנר והוט מובייל חולקות רשת אחת, ולכן התוצאה שלהן זהה.',
      note: 'זו הערכה, לא מדידת קליטה: היא מחושבת ממרחק אתרי השידור הפעילים ומטווח משוער לכל סוג אתר. מבנים, טופוגרפיה ועומס ברשת לא נלקחים בחשבון, ובתוך בניינים הקליטה בדרך כלל חלשה יותר. לפני מעבר מפעיל כדאי לבקש ממנו סים לניסיון.',
      source: 'מקור: המשרד להגנת הסביבה, מאגר אתרי שידור סלולריים פעילים (data.gov.il). איתור כתובת: OpenStreetMap.',
      updated: 'הנתונים עודכנו ב-{d}.',
      err: {
        'address not found in Israel': 'הכתובת לא נמצאה בישראל. נסו לכתוב רחוב, מספר ועיר.',
        'geocoder unavailable': 'שירות איתור הכתובות לא זמין כרגע. נסו שוב בעוד דקה.',
        'point outside Israel': 'המיקום מחוץ לישראל.',
        locate: 'לא התקבלה הרשאה למיקום.',
        noGeo: 'הדפדפן לא תומך באיתור מיקום.',
        generic: 'הבדיקה נכשלה. נסו שוב בעוד רגע.',
      },
      goto: 'לאתר {carrier}',
    },
    wizTitle: 'מתאימים לצרכים שלכם',
    qBudget: 'כמה לשלם בחודש?',
    budget: [
      { v: 'all', l: 'הכול' }, { v: 20, l: 'עד ₪20' },
      { v: 40, l: 'עד ₪40' }, { v: 60, l: 'עד ₪60' },
    ],
    qGb: 'כמה גלישה צריך?',
    gb: [
      { v: 'all', l: 'הכול' }, { v: '50', l: 'עד 50GB' }, { v: '200', l: '50-200GB' },
      { v: '1000', l: '200-1000GB' }, { v: '1000+', l: 'מעל 1000GB' },
      { v: 'unl', l: 'ללא הגבלה' },
    ],
    qGen: 'איזו רשת?',
    gen: [
      { v: 'all', l: 'הכול' }, { v: '5g', l: '5G' }, { v: '5gp', l: '5G מתועדף' },
    ],
    qMore: 'הטבות וסינונים',
    facetChips: [
      { v: 'roaming', l: 'כולל גלישה בחו"ל' }, { v: 'esim', l: 'eSIM' },
      { v: 'apps', l: 'אפליקציות חינם' }, { v: 'kosher', l: 'מסלול כשר' },
    ],
    byCarrier: 'לפי מפעיל',
    sortLabel: 'מיון',
    sorts: [
      { v: 'price_asc', l: 'מהזול ליקר' }, { v: 'price_desc', l: 'מהיקר לזול' },
      { v: 'gb_desc', l: 'הכי הרבה גלישה' }, { v: 'ppgb', l: '₪ לכל GB' },
    ],
    topPicks: 'ההמלצות שלנו',
    badges: ['המשתלמת ביותר', 'הזולה ביותר', 'ללא הגבלה במחיר הטוב ביותר'],
    allPlans: 'כל החבילות',
    resultsN: '{n} חבילות מתאימות',
    perMonth: 'לחודש',
    unlimited: 'ללא הגבלה', noData: 'ללא גלישה', voiceOnly: 'מסלול שיחות בלבד',
    minutesU: 'דקות', daysU: 'ימים', dayU: 'יום', perGB: '/GB',
    promoLine: '{m} חודשים ראשונים ב-₪{p}',
    conditional: 'מחיר מותנה',
    conditionalHint: 'המחיר תלוי בתנאים (מספר קווים / מועדון) - הפרטים המלאים בכפתור "פרטים"',
    details: 'פרטים', close: 'סגירה', terms: 'עיקרי התוכנית (PDF)',
    goto: 'לאתר {carrier} ↗',
    empty: 'אין חבילות שמתאימות לסינון הזה - נסו לשנות אותו.',
    loading: 'טוענים את החבילות…',
    alertTitle: 'לקבל התראה כשמחיר יורד?',
    alertSub: 'נשלח התראה כשחבילת סלולר מוזלת. התראה אחת לכל מכשיר, בלי ספאם.',
    alertAll: 'כל המפעילים',
    alertBtn: 'הפעלת התראה', alertBusy: 'רק רגע…',
    alertOn: 'התראת ירידת מחיר פעילה',
    alertOnSub: 'נעדכן ברגע שחבילה מוזלת. אפשר לבטל בכל רגע.',
    alertOff: 'ביטול',
    alertDenied: 'ההתראות חסומות בדפדפן הזה - צריך לאפשר אותן בהגדרות האתר ולנסות שוב.',
    alertErr: 'לא הצלחנו להפעיל את ההתראה. נסו שוב בעוד רגע.',
    remBell: 'עדכונים על המסלול הזה',
    remTitle: 'עדכונים על המסלול הזה',
    remSub: 'השאירו מייל או וואטסאפ ונעדכן אתכם. בכל הודעה יש קישור הסרה.',
    remOpt1: 'חבילה דומה במחיר טוב יותר',
    remOpt1Sub: 'נשווה מול כל המפעילים ונעדכן כשמופיעה חבילה עם לפחות אותה גלישה במחיר נמוך יותר.',
    remOpt2: 'תזכורת לסיום תקופת המסלול',
    remOpt2Sub: 'נזכיר לפני שתקופת המסלול מסתיימת, כדי שתספיקו לשמר תנאים או להשוות.',
    remEndDate: 'תאריך סיום המסלול',
    remWhen: 'מתי להזכיר?',
    remDays: [
      { v: 3, l: '3 ימים לפני' }, { v: 7, l: 'שבוע לפני' },
      { v: 14, l: 'שבועיים לפני' }, { v: 30, l: 'חודש לפני' },
    ],
    remOffers: 'לצרף לתזכורת גם הצעות דומות מהשוק',
    remEmail: 'אימייל',
    remPhone: 'וואטסאפ (מספר נייד)',
    remContactHint: 'מספיק למלא אחד מהשניים.',
    remPaid: 'כמה אתם משלמים בפועל בחודש? (לא חובה)',
    remPaidHint: 'אם המחיר שלכם שונה מהמחירון - נשווה מול מה שאתם באמת משלמים.',
    remSubmit: 'הרשמה לעדכונים',
    remBusy: 'רק רגע…',
    remOkTitle: 'ההרשמה הושלמה!',
    remOkEmail: 'נעדכן אתכם במייל.',
    remOkWa: 'נעדכן אתכם בוואטסאפ.',
    remOkBoth: 'נעדכן אתכם במייל ובוואטסאפ.',
    remErr: 'ההרשמה לא הצליחה. בדקו את הפרטים ונסו שוב.',
    remErrContact: 'צריך למלא אימייל או מספר וואטסאפ.',
    remErrKinds: 'בחרו לפחות סוג עדכון אחד.',
    remErrDate: 'בחרו תאריך סיום עתידי.',
    remPrivacy: 'הפרטים משמשים רק לשליחת העדכונים שביקשתם ונשמרים עד להסרה. המשלוח נעשה דרך ספקי מייל ווואטסאפ מטעמנו. פרטים מלאים ב',
    // Per-plan-type overrides for the reminder modal (roaming packages are
    // one-time buys; content dates are user-chosen, e.g. a free-trial end).
    remByType: {
      roaming: {
        opt1: 'חבילת חו"ל דומה במחיר טוב יותר',
        opt1Sub: 'נשווה מול חבילות החו"ל של כל המפעילים ונעדכן כשמופיעה חבילה עם לפחות אותה גלישה ואותם ימים במחיר נמוך יותר.',
        opt2: 'תזכורת לסיום החבילה',
        opt2Sub: 'נזכיר לפני שהחבילה מסתיימת - כדי שתספיקו לחדש או להשוות להמשך הנסיעה.',
        endDate: 'תאריך סיום החבילה',
        hidePaid: true,
      },
      content: {
        opt1: 'אותו שירות במחיר טוב יותר',
        opt1Sub: 'נעדכן כשאותו שירות מוצע אצל מפעיל אחר במחיר נמוך יותר.',
        opt2: 'תזכורת לתאריך שתבחרו',
        opt2Sub: 'למשל לפני סיום תקופת ניסיון חינם - כדי להחליט בזמן אם להמשיך או לבטל.',
        endDate: 'תאריך',
      },
    },
    roamTitle: 'חבילות חו"ל של המפעילים',
    roamSub: 'חבילות גלישה ושיחות לחו"ל על המספר הקיים - בלי להחליף סים.',
    roamSearch: 'חיפוש יעד (למשל יוון)…',
    countriesN: '{n} מדינות',
    roamCount: '{n} מתוך {total} חבילות כוללות את היעד',
    roamCountAll: 'כל {total} החבילות כוללות את היעד - רוב חבילות המפעילים תקפות בעשרות מדינות',
    roamIncl: 'כולל {c}',
    appsN: 'גלישה חופשית ב-{n} אפליקציות',
    esimCross: 'טסים לחו"ל? כדאי להשוות גם eSIM גלובלי',
    esimCrossSub: 'חבילות eSIM ליותר מ-150 יעדים מכ-40 ספקים - שווה להשוות מול חבילת הנדידה של המפעיל.',
    esimCrossBtn: 'להשוואת eSIM ↗',
    contentTitle: 'שירותים נוספים של המפעילים',
    contentSub: 'שירותי תוכן נלווים - סייבר, נורטון, שיר בהמתנה ועוד - והמחיר אצל כל מפעיל.',
    freeTrial: 'ניסיון חינם',
    trust: 'משווים את כל <b>10 מפעילי הסלולר בישראל</b><br>מתעדכן פעמיים ביום על ידי מנוע המודיעין של MOCA',
    disclaim: 'המחירים נאספים אוטומטית מאתרי המפעילים ומתעדכנים פעמיים ביום. המחיר המחייב הוא המחיר שמוצג באתר המפעיל.',
    poweredFree: 'חינם · ללא הרשמה',
    privacyL: 'מדיניות פרטיות', termsL: 'תנאי שימוש',
    cookiesL: 'מדיניות עוגיות', accessL: 'הצהרת נגישות',
    toLangAria: 'Switch to English', skipL: 'דילוג לתוכן', tabsAria: 'סוג ההשוואה',
    external: 'אתר חיצוני, נפתח בחלון חדש',
    remConsent: 'אני מסכימ/ה לקבל את העדכונים שסימנתי במייל או בוואטסאפ, ומאשר/ת שהפרטים יישמרו לצורך זה עד להסרה. חלק מההודעות מציגות הצעות של מפעילים אחרים ומסומנות כ"פרסומת".',
    remMarketing: 'לשלוח לי גם עדכון שוק תקופתי (כפעם בחודש) ומעקב אחרי חידוש המסלול (רשות).',
    remErrConsent: 'כדי להירשם צריך לאשר את תיבת ההסכמה.',
  },
  en: {
    dir: 'ltr', other: 'עב', otherLang: 'he',
    brandTag: 'Mobile Plan Compare',
    heroTitle: 'How much should a mobile plan cost?',
    heroSub: 'Free comparison of Israeli mobile plans, no sign-up. All 10 carriers, with prices collected from the carriers’ sites twice a day.',
    updated: 'Prices updated',
    billCtaQ: 'Bill too high?', billCtaGo: 'Tap to check',
    tabs: [
      { v: 'domestic', l: 'Plans in Israel' },
      { v: 'roaming', l: 'Roaming abroad' },
      { v: 'content', l: 'Add-on services' },
      { v: 'coverage', l: 'Coverage check' },
    ],
    cov: {
      title: 'Coverage check by address',
      sub: 'Type an address and see which carriers reach it and on which generation (5G, 4G). Before switching, check your home and your workplace.',
      label: 'Address',
      placeholder: 'Street, number, city',
      check: 'Check',
      locate: 'My location',
      examples: 'For example:',
      ex: ['Dizengoff 50, Tel Aviv', 'Mitzpe Ramon', 'Kiryat Shmona'],
      checking: 'Checking coverage…',
      checkedFor: 'Checked for',
      map: 'Show on map',
      status: { covered: 'Covered', fringe: 'Edge of coverage', likely_none: 'Likely no coverage', no_data: 'Not enough data', host_unknown: 'No data' },
      level: { strong: 'Strong', ok: 'OK', fringe: 'Edge', not_seen: 'Not found' },
      own: 'Own network',
      on: 'On the {net} network',
      choice: 'On the {nets} network, chosen at sign-up', or: ' or ',
      unknown: 'The carrier has not published which network it uses, so there is no estimate',
      nearest: 'Nearest site: {d}',
      m: '{n} m', km: '{n} km',
      shared: 'Partner and HOT Mobile share one network, so their result is the same.',
      note: 'This is an estimate, not a reception measurement: it is computed from the distance to active cell sites and an assumed reach per site type. Buildings, terrain and network load are not taken into account, and reception indoors is usually weaker. Before switching, ask the carrier for a trial SIM.',
      source: 'Source: Ministry of Environmental Protection, active cellular sites (data.gov.il). Geocoding: OpenStreetMap.',
      updated: 'Data updated {d}.',
      err: {
        'address not found in Israel': 'Address not found in Israel. Try street, number and city.',
        'geocoder unavailable': 'The address lookup service is unavailable. Try again in a minute.',
        'point outside Israel': 'The location is outside Israel.',
        locate: 'Location permission was not granted.',
        noGeo: 'This browser cannot share a location.',
        generic: 'The check failed. Try again in a moment.',
      },
      goto: 'Go to {carrier}',
    },
    wizTitle: 'Matched to your needs',
    qBudget: 'Monthly budget?',
    budget: [
      { v: 'all', l: 'Any' }, { v: 20, l: 'Up to ₪20' },
      { v: 40, l: 'Up to ₪40' }, { v: 60, l: 'Up to ₪60' },
    ],
    qGb: 'How much data?',
    gb: [
      { v: 'all', l: 'Any' }, { v: '50', l: 'Up to 50GB' }, { v: '200', l: '50-200GB' },
      { v: '1000', l: '200-1000GB' }, { v: '1000+', l: 'Over 1000GB' },
      { v: 'unl', l: 'Unlimited' },
    ],
    qGen: 'Network?',
    gen: [
      { v: 'all', l: 'Any' }, { v: '5g', l: '5G' }, { v: '5gp', l: 'Priority 5G' },
    ],
    qMore: 'Perks & filters',
    facetChips: [
      { v: 'roaming', l: 'Roaming included' }, { v: 'esim', l: 'eSIM' },
      { v: 'apps', l: 'Free apps' }, { v: 'kosher', l: 'Kosher plan' },
    ],
    byCarrier: 'By carrier',
    sortLabel: 'Sort',
    sorts: [
      { v: 'price_asc', l: 'Cheapest first' }, { v: 'price_desc', l: 'Priciest first' },
      { v: 'gb_desc', l: 'Most data' }, { v: 'ppgb', l: '₪ per GB' },
    ],
    topPicks: 'Our picks',
    badges: ['BEST VALUE', 'CHEAPEST', 'BEST UNLIMITED'],
    allPlans: 'All plans',
    resultsN: '{n} matching plans',
    perMonth: 'per month',
    unlimited: 'Unlimited', noData: 'No data', voiceOnly: 'Voice-only plan',
    minutesU: 'minutes', daysU: 'days', dayU: 'day', perGB: '/GB',
    promoLine: 'First {m} months at ₪{p}',
    conditional: 'Conditional price',
    conditionalHint: 'Price depends on conditions (number of lines / club membership) - full details under "Details"',
    details: 'Details', close: 'Close', terms: 'Plan terms (PDF)',
    goto: 'Visit {carrier} ↗',
    empty: 'No plans match this filter - try changing it.',
    loading: 'Loading plans…',
    alertTitle: 'Get an alert when prices drop?',
    alertSub: 'We notify you when a mobile plan gets cheaper. One alert per device, no spam.',
    alertAll: 'All carriers',
    alertBtn: 'Enable alert', alertBusy: 'One sec…',
    alertOn: 'Price-drop alert is active',
    alertOnSub: 'We ping you the moment a plan gets cheaper. Cancel anytime.',
    alertOff: 'Cancel',
    alertDenied: 'Notifications are blocked in this browser - allow them in site settings and try again.',
    alertErr: 'Could not enable the alert. Try again in a moment.',
    remBell: 'Get updates on this plan',
    remTitle: 'Get updates on this plan',
    remSub: 'Leave an email or WhatsApp number and we will keep you posted. No spam - every message has an unsubscribe link.',
    remOpt1: 'A similar plan at a better price',
    remOpt1Sub: 'We compare all carriers and alert you when a plan with at least the same data shows up for less.',
    remOpt2: 'Reminder before your plan term ends',
    remOpt2Sub: 'We remind you before the term ends, so you have time to renegotiate or compare.',
    remEndDate: 'Plan term end date',
    remWhen: 'When should we remind you?',
    remDays: [
      { v: 3, l: '3 days before' }, { v: 7, l: 'A week before' },
      { v: 14, l: 'Two weeks before' }, { v: 30, l: 'A month before' },
    ],
    remOffers: 'Attach similar market offers to the reminder',
    remEmail: 'Email',
    remPhone: 'WhatsApp (mobile number)',
    remContactHint: 'Filling in just one of the two is enough.',
    remPaid: 'What do you actually pay per month? (optional)',
    remPaidHint: 'If your price differs from the rate card - we compare against what you really pay.',
    remSubmit: 'Sign up for updates',
    remBusy: 'One sec…',
    remOkTitle: 'You are signed up!',
    remOkEmail: 'We will update you by email.',
    remOkWa: 'We will update you on WhatsApp.',
    remOkBoth: 'We will update you by email and WhatsApp.',
    remErr: 'Signup failed. Check the details and try again.',
    remErrContact: 'Enter an email or a WhatsApp number.',
    remErrKinds: 'Pick at least one update type.',
    remErrDate: 'Pick a future end date.',
    remPrivacy: 'Your details are used only for the updates you asked for and kept until you unsubscribe. Delivery runs through email and WhatsApp providers acting for us. Full details in the',
    remByType: {
      roaming: {
        opt1: 'A similar roaming package at a better price',
        opt1Sub: 'We compare all carriers and alert you when a package with at least the same data and days shows up for less.',
        opt2: 'Reminder before the package ends',
        opt2Sub: 'We remind you before the package expires - so you can top up or compare for the rest of the trip.',
        endDate: 'Package end date',
        hidePaid: true,
      },
      content: {
        opt1: 'The same service at a better price',
        opt1Sub: 'We alert you when this service is offered by another carrier for less.',
        opt2: 'A reminder on a date you pick',
        opt2Sub: 'For example before a free trial ends - so you can decide in time whether to keep or cancel.',
        endDate: 'Date',
      },
    },
    roamTitle: 'Carrier roaming packages',
    roamSub: 'Data & calls abroad on your existing number - no SIM swap.',
    roamSearch: 'Search a destination (e.g. Greece)…',
    countriesN: '{n} countries',
    roamCount: '{n} of {total} packages cover this destination',
    roamCountAll: 'All {total} packages cover this destination - most carrier packages are valid in dozens of countries',
    roamIncl: 'Covers {c}',
    appsN: 'Free browsing in {n} apps',
    esimCross: 'Flying abroad? Compare global eSIMs too',
    esimCrossSub: 'eSIM plans for 150+ destinations from about 40 providers - worth comparing against your carrier’s roaming package.',
    esimCrossBtn: 'Compare eSIMs ↗',
    contentTitle: 'Carrier add-on services',
    contentSub: 'Content add-ons - cyber protection, Norton, ringback tones and more - priced per carrier.',
    freeTrial: 'Free trial',
    trust: 'Comparing all <b>10 Israeli mobile carriers</b><br>Refreshed twice a day by MOCA market intelligence',
    disclaim: 'Prices are collected automatically from the carriers’ sites and refreshed twice a day. The binding price is the one shown on the carrier’s site.',
    poweredFree: 'Free · no sign-up',
    privacyL: 'Privacy policy', termsL: 'Terms of use',
    cookiesL: 'Cookie policy', accessL: 'Accessibility statement',
    toLangAria: 'עבור לעברית', skipL: 'Skip to content', tabsAria: 'Comparison type',
    external: 'external site, opens in a new tab',
    remConsent: 'I agree to receive the updates I ticked by email or WhatsApp, and to my details being kept for that purpose until I unsubscribe. Some messages present other carriers\' offers and are labelled as advertising.',
    remMarketing: 'Also send me a periodic market update (about monthly) and a renewal follow-up (optional).',
    remErrConsent: 'Please tick the consent box to sign up.',
  },
}

const DATE_LOCALES = { en: 'en-GB', he: 'he-IL' }

const CSS = `
#mobile-app{--c1:#5c3317;--c2:#c9622f;--bg:#f9f4ee;--cream:#f5ede0;--ink:#3b1f0d;--sub:#7d5f40;--muted:#6f553b;--line:#e0cdb5;--card:#fff;--down:#4a7c3f;--down-text:#3d6a33;--warn:#b4472d;--r:20px;
  font-family:'Assistant',system-ui,-apple-system,'Segoe UI',sans-serif;background:var(--bg);color:var(--ink);min-height:100dvh;-webkit-font-smoothing:antialiased}
#mobile-app *{box-sizing:border-box;margin:0;padding:0}
#mobile-app :focus-visible{outline:3px solid var(--c1);outline-offset:2px}
#mobile-app .hero :focus-visible{outline-color:#fff}
#mobile-app .skip{position:absolute;inset-inline-start:-999px;top:8px;background:#fff;color:var(--c1);padding:8px 14px;border-radius:8px;font-weight:800;z-index:100}
#mobile-app .skip:focus{inset-inline-start:12px}
#mobile-app a{color:#8f3f16}
#mobile-app .rem-check label,#mobile-app .rem-opt-head label{cursor:pointer}
#mobile-app .page{max-width:560px;margin:0 auto;min-height:100dvh;display:flex;flex-direction:column}
#mobile-app .hero{position:relative;overflow:hidden;color:#fff;background:linear-gradient(150deg,var(--c1),color-mix(in srgb,var(--c1),#000 32%));padding:22px 22px 26px;border-radius:0 0 30px 30px}
#mobile-app .hero::before{content:"";position:absolute;inset:auto -70px -120px auto;width:260px;height:260px;border-radius:50%;background:color-mix(in srgb,var(--c2),transparent 70%)}
#mobile-app .hero::after{content:"";position:absolute;top:-90px;inset-inline-start:-60px;width:220px;height:220px;border-radius:50%;background:color-mix(in srgb,#fff,transparent 90%)}
#mobile-app .hero>*{position:relative;z-index:1}
#mobile-app .hero-top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:22px}
#mobile-app .brand{display:flex;align-items:center;gap:10px}
#mobile-app .bolt{width:40px;height:40px;border-radius:12px;background:#fff;color:var(--c1);display:flex;align-items:center;justify-content:center;font-size:20px;box-shadow:0 4px 14px rgba(0,0,0,.25)}
#mobile-app .brand-name{font-weight:800;font-size:17px;line-height:1;letter-spacing:.3px}
#mobile-app .brand-tag{font-size:11px;letter-spacing:2px;opacity:.92;font-weight:600;margin-top:3px}
#mobile-app .hero-actions{display:flex;align-items:center;gap:8px}
#mobile-app .back-dash{display:inline-flex;align-items:center;gap:6px;border:1.5px solid rgba(255,255,255,.55);background:rgba(255,255,255,.12);color:#fff;border-radius:999px;padding:6px 14px;font-weight:700;font-size:13px;text-decoration:none;white-space:nowrap}
#mobile-app .back-dash:hover{background:rgba(255,255,255,.22)}
#mobile-app .lang{border:1.5px solid rgba(255,255,255,.55);background:rgba(255,255,255,.12);color:#fff;border-radius:999px;padding:6px 14px;font:inherit;font-weight:700;font-size:13px;cursor:pointer}
#mobile-app .hero h1{font-size:25px;font-weight:800;line-height:1.2;margin-bottom:9px}
#mobile-app .hero p{font-size:14.5px;line-height:1.5;opacity:.9;max-width:42ch}
#mobile-app .updated{display:inline-flex;align-items:center;gap:7px;margin-top:14px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);padding:6px 12px;border-radius:999px;font-size:12px;font-weight:600}
#mobile-app .bill-cta{display:flex;align-items:center;gap:12px;width:100%;max-width:440px;margin-top:18px;padding:12px 16px 12px 14px;border:0;border-radius:18px;background:#fff;color:var(--ink);font:inherit;text-align:start;cursor:pointer;box-shadow:0 12px 30px rgba(20,8,0,.28);transition:transform .16s ease,box-shadow .16s ease}
#mobile-app .bill-cta:hover{transform:translateY(-2px);box-shadow:0 16px 36px rgba(20,8,0,.34)}
#mobile-app .bill-cta:active{transform:translateY(0) scale(.985)}
#mobile-app .bill-cta.on{box-shadow:0 0 0 3px var(--c2),0 12px 30px rgba(20,8,0,.28)}
#mobile-app .bill-cta-ico{flex:none;width:44px;height:44px;border-radius:13px;display:grid;place-items:center;background:var(--c2);color:#fff}
#mobile-app .bill-cta-txt{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px;line-height:1.25}
#mobile-app .bill-cta-q{font-size:17px;font-weight:800;color:var(--ink)}
#mobile-app .bill-cta-go{font-size:14px;font-weight:700;color:#8f3f16}
#mobile-app .bill-cta-arr{flex:none;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:var(--cream);color:var(--c1);font-size:17px;font-weight:800;transition:transform .16s ease}
#mobile-app[dir=rtl] .bill-cta:hover .bill-cta-arr{transform:translateX(-3px)}
#mobile-app[dir=ltr] .bill-cta:hover .bill-cta-arr{transform:translateX(3px)}
@media (prefers-reduced-motion:reduce){#mobile-app .bill-cta,#mobile-app .bill-cta-arr{transition:none}#mobile-app .bill-cta:hover,#mobile-app .bill-cta:hover .bill-cta-arr{transform:none}}
#mobile-app .dot{width:7px;height:7px;border-radius:50%;background:#7fd99b;box-shadow:0 0 0 3px rgba(127,217,155,.25);}
@keyframes mpulse{50%{box-shadow:0 0 0 6px rgba(127,217,155,.08)}}
#mobile-app main{padding:14px 16px 8px;display:flex;flex-direction:column;gap:18px;flex:1}
#mobile-app .card{background:var(--card);border-radius:var(--r);padding:18px;box-shadow:0 6px 24px rgba(70,45,20,.07)}
#mobile-app .sec{font-size:17px;font-weight:700;margin-bottom:12px}
#mobile-app .tabs{display:flex;gap:8px;margin-top:6px;flex-wrap:wrap}
#mobile-app .tabs .tab{flex:1 1 calc(50% - 4px)}
@media (min-width:520px){#mobile-app .tabs .tab{flex:1 1 0}}
#mobile-app .cov-lbl{display:block;font-size:12.5px;font-weight:800;color:var(--sub);margin-bottom:6px}
#mobile-app .cov-in{width:100%;border:1.6px solid var(--line);background:var(--bg);border-radius:14px;padding:12px 14px;font:inherit;font-size:15px;font-weight:600;color:var(--ink)}
#mobile-app .cov-btns{display:flex;gap:8px;margin-top:10px}
#mobile-app .cov-btns .get:disabled,#mobile-app .cov-ghost:disabled{opacity:.55;cursor:default}
#mobile-app .cov-ghost{flex:1;border:1.5px solid var(--c1);background:var(--card);color:var(--c1);border-radius:11px;cursor:pointer;font:inherit;font-weight:800;font-size:13px;padding:10px 15px}
#mobile-app .cov-ex{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline;margin-top:12px;font-size:12.5px;color:var(--sub);font-weight:600}
#mobile-app .cov-ex button{background:none;border:0;padding:0;font:inherit;font-weight:800;color:#8f3f16;text-decoration:underline;text-underline-offset:2px;cursor:pointer}
#mobile-app .cov-err{margin-top:12px;color:var(--warn);font-weight:700;font-size:13.5px}
#mobile-app .cov-where{display:flex;justify-content:space-between;align-items:center;gap:10px;padding-bottom:10px;margin-bottom:4px;border-bottom:1px solid var(--cream)}
#mobile-app .cov-place{font-size:15px;font-weight:800;overflow-wrap:anywhere}
#mobile-app .cov-small{font-size:12px;color:var(--sub);font-weight:600}
#mobile-app .cov-row{padding:12px 0;border-bottom:1px solid var(--cream)}
#mobile-app .cov-row:last-of-type{border-bottom:0}
#mobile-app .cov-head{display:flex;align-items:center;gap:10px}
#mobile-app .cov-name{font-size:14.5px;font-weight:800}
#mobile-app .cov-pill{font-size:11.5px;font-weight:800;border-radius:999px;padding:3px 10px;white-space:nowrap;flex:none}
#mobile-app .cov-pill.ok{background:#e5efe0;color:var(--down-text)}
#mobile-app .cov-pill.warn{background:#f8ead9;color:#8a4a17}
#mobile-app .cov-pill.bad{background:#f6e1db;color:#8f3520}
#mobile-app .cov-pill.mute{background:var(--cream);color:var(--muted)}
#mobile-app .cov-techs{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
#mobile-app .cov-tech{font-size:12px;font-weight:700;border-radius:9px;padding:4px 9px;background:var(--cream);color:var(--muted)}
#mobile-app .cov-tech b{font-weight:800;margin-inline-end:3px}
#mobile-app .cov-tech.strong,#mobile-app .cov-tech.ok{background:#e5efe0;color:var(--down-text)}
#mobile-app .cov-tech.fringe{background:#f8ead9;color:#8a4a17}
#mobile-app .cov-link{background:none;border:0;padding:0;margin-top:8px;font:inherit;font-size:12.5px;font-weight:800;color:#8f3f16;cursor:pointer;text-decoration:underline;text-underline-offset:2px}
#mobile-app .cov-note{font-size:11.5px;line-height:1.6;color:var(--muted);margin:12px 4px 0;font-weight:600}
#mobile-app .tab{flex:1;border:1.5px solid var(--line);background:var(--card);border-radius:14px;cursor:pointer;padding:11px 8px;font:inherit;font-size:13.5px;font-weight:700;color:var(--sub);box-shadow:0 6px 24px rgba(70,45,20,.07);transition:all .15s}
#mobile-app .tab.on{background:var(--c1);border-color:var(--c1);color:#fff}
#mobile-app .wizard h2{font-size:16.5px;font-weight:800;margin-bottom:4px}
#mobile-app .q{font-size:13px;font-weight:700;color:var(--c1);margin:14px 0 8px}
#mobile-app .chips{display:flex;gap:8px;flex-wrap:wrap}
#mobile-app .chip{border:1.5px solid var(--line);background:rgba(255,255,255,.55);border-radius:14px;cursor:pointer;padding:9px 13px;font:inherit;font-size:13.5px;font-weight:700;color:var(--ink);transition:all .15s;flex:1 1 auto;text-align:center;min-width:64px}
#mobile-app .chip.on{background:var(--c1);border-color:var(--c1);color:#fff}
#mobile-app .fchip{border:1.5px solid var(--line);background:#fff;border-radius:999px;cursor:pointer;padding:7px 13px;font:inherit;font-size:12.5px;font-weight:700;color:var(--sub);transition:all .15s}
#mobile-app .fchip.on{background:color-mix(in srgb,var(--c2),#fff 82%);border-color:var(--c2);color:color-mix(in srgb,var(--c2),#000 30%)}
#mobile-app .carrier-row{display:flex;gap:7px;flex-wrap:wrap}
#mobile-app .cpick{display:inline-flex;align-items:center;gap:6px;border:1.5px solid var(--line);background:#fff;border-radius:999px;cursor:pointer;padding:5px 11px 5px 7px;font:inherit;font-size:12px;font-weight:700;color:var(--ink);transition:all .15s}
#mobile-app[dir=rtl] .cpick{padding:5px 7px 5px 11px}
#mobile-app .cpick img{width:20px;height:20px;object-fit:contain;border-radius:6px;background:#fff}
#mobile-app .cpick.on{border-color:var(--c1);background:var(--cream);box-shadow:inset 0 0 0 1px var(--c1)}
#mobile-app .list-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;flex-wrap:wrap}
#mobile-app .count-pill{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;color:var(--c1);background:color-mix(in srgb,var(--c1),#fff 90%);border:1px solid color-mix(in srgb,var(--c1),#fff 78%);padding:5px 11px;border-radius:999px}
#mobile-app .sort-select{position:relative}
#mobile-app .sort-select select{appearance:none;-webkit-appearance:none;border:1.5px solid var(--line);background:#fff;color:var(--c1);border-radius:999px;padding-block:6px;padding-inline-start:13px;padding-inline-end:30px;font:inherit;font-size:12.5px;font-weight:700;cursor:pointer;outline:none;max-width:190px;text-overflow:ellipsis}
#mobile-app .sort-select select:focus-visible,#mobile-app .alert-select:focus-visible{outline:3px solid var(--c1);outline-offset:2px}
#mobile-app .sort-select .chev{position:absolute;inset-inline-end:11px;top:50%;transform:translateY(-50%);pointer-events:none;color:var(--muted)}
#mobile-app .pick{background:var(--card);border-radius:var(--r);padding:16px;margin-bottom:10px;box-shadow:0 6px 24px rgba(70,45,20,.07);border:1.5px solid transparent}
#mobile-app .pick.first{border-color:var(--c2);box-shadow:0 10px 30px color-mix(in srgb,var(--c2),transparent 74%)}
#mobile-app .badge{display:inline-block;font-size:10.5px;font-weight:800;letter-spacing:.6px;padding:4px 10px;border-radius:999px;margin-bottom:10px;margin-inline-end:6px}
#mobile-app .badge.b1{background:color-mix(in srgb,var(--c2),#fff 75%);color:color-mix(in srgb,var(--c2),#000 35%)}
#mobile-app .badge.b2{background:#e3f3e9;color:#246b43}
#mobile-app .badge.b3{background:#efe7f7;color:#6b3fa0}
#mobile-app .deal{background:var(--card);border-radius:16px;padding:13px 14px;margin-bottom:8px;box-shadow:0 3px 12px rgba(70,45,20,.05)}
#mobile-app .deal-row{display:flex;align-items:center;gap:12px}
#mobile-app .pchip{width:42px;height:42px;border-radius:13px;flex:none;color:#fff;font-weight:800;font-size:13px;display:flex;align-items:center;justify-content:center;letter-spacing:.4px}
#mobile-app .pchip.logo{background:#fff;border:1.5px solid;padding:5px}
#mobile-app .pchip.logo img{width:100%;height:100%;object-fit:contain;display:block}
#mobile-app .deal-info{flex:1;min-width:0}
#mobile-app .deal-provider{font-weight:800;font-size:14.5px}
#mobile-app .deal-name{font-size:12.5px;color:var(--sub);font-weight:700;margin-top:1px}
#mobile-app .deal-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px;font-size:12.5px;color:var(--sub);font-weight:600;margin-top:2px;line-height:1.5}
#mobile-app .deal-meta .deal-sep{opacity:.45}
#mobile-app .deal-price{text-align:end}
#mobile-app[dir=rtl] .deal-price{text-align:start}
#mobile-app .price-main{font-weight:800;font-size:18px;white-space:nowrap}
#mobile-app .price-sub{font-size:11px;color:var(--sub);font-weight:600;white-space:nowrap}
#mobile-app .price-promo{font-size:11px;color:var(--down);font-weight:700;white-space:nowrap}
#mobile-app .tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
#mobile-app .tag{font-size:10.5px;font-weight:700;background:var(--bg);border:1px solid var(--line);color:var(--sub);padding:3px 9px;border-radius:999px}
#mobile-app .tag.ok{background:color-mix(in srgb,#4a7c3f,#fff 88%);border-color:color-mix(in srgb,#4a7c3f,#fff 55%);color:#3d6a33}
#mobile-app .tag.warn{background:color-mix(in srgb,var(--warn),#fff 90%);border-color:color-mix(in srgb,var(--warn),#fff 55%);color:var(--warn)}
#mobile-app .deal-bottom{display:flex;align-items:center;gap:8px;margin-top:11px}
#mobile-app .get{flex:1;border:0;border-radius:11px;cursor:pointer;background:var(--c1);color:#fff;font:inherit;font-weight:800;font-size:13px;padding:10px 15px;transition:transform .12s,opacity .12s}
#mobile-app .get:hover{opacity:.94}
#mobile-app .get:active{transform:scale(.985);opacity:.9}
#mobile-app .ghost{border:1.5px solid var(--line);background:#fff;color:var(--c1);border-radius:11px;cursor:pointer;font:inherit;font-weight:700;font-size:13px;padding:9px 14px;transition:all .15s}
#mobile-app .ghost:hover{border-color:var(--c2)}
#mobile-app .empty{padding:26px;text-align:center;color:var(--sub);font-weight:600;font-size:13.5px}
#mobile-app .search-wrap{position:relative;margin-bottom:12px}
#mobile-app .search{width:100%;border:1.6px solid var(--line);background:var(--bg);border-radius:14px;padding:12px 44px 12px 14px;font:inherit;font-size:15px;font-weight:600;color:var(--ink);outline:none}
#mobile-app[dir=ltr] .search{padding:12px 14px 12px 44px}
#mobile-app .search:focus-visible{border-color:var(--c1);outline:3px solid var(--c1);outline-offset:2px}
#mobile-app .search-ic{position:absolute;inset-inline-end:14px;top:50%;transform:translateY(-50%);color:var(--muted);pointer-events:none}
#mobile-app .cross{display:flex;align-items:center;gap:12px;background:linear-gradient(135deg,color-mix(in srgb,var(--c2),#fff 88%),#fff);border:1.5px solid color-mix(in srgb,var(--c2),#fff 60%)}
#mobile-app .cross .alert-tx b{font-size:14px}
#mobile-app .cross-btn{border:0;border-radius:12px;background:var(--c2);color:#fff;font:inherit;font-weight:800;font-size:12.5px;padding:10px 14px;cursor:pointer;white-space:nowrap}
#mobile-app .svc-row{display:flex;align-items:center;gap:11px;padding:10px 0;border-bottom:1px dashed var(--line)}
#mobile-app .svc-row:last-child{border-bottom:0}
#mobile-app .svc-row .pchip{width:36px;height:36px;border-radius:11px}
#mobile-app .svc-meta{flex:1;min-width:0}
#mobile-app .svc-carrier{font-weight:800;font-size:13.5px}
#mobile-app .svc-note{font-size:11.5px;color:var(--sub);font-weight:600;line-height:1.4;margin-top:1px}
#mobile-app .svc-price{font-weight:800;font-size:14px;white-space:nowrap}
#mobile-app .trial{display:inline-block;font-size:10px;font-weight:800;background:#e3f3e9;color:#246b43;border-radius:999px;padding:2px 8px;margin-inline-start:6px}
#mobile-app .alertcard{display:flex;align-items:center;gap:12px;position:relative;flex-wrap:wrap}
#mobile-app .alert-ic{width:42px;height:42px;border-radius:13px;background:color-mix(in srgb,var(--c2),#fff 82%);color:var(--c2);display:flex;align-items:center;justify-content:center;flex:none}
#mobile-app .alert-ic.ok{background:#e3f3e9;color:#246b43}
#mobile-app .alert-tx{flex:1;min-width:0}
#mobile-app .alert-tx b{display:block;font-size:14px;line-height:1.35}
#mobile-app .alert-tx span{display:block;font-size:12.5px;color:var(--sub);line-height:1.45;margin-top:2px}
#mobile-app .alert-btn{border:0;border-radius:12px;background:var(--c1);color:#fff;font:inherit;font-weight:800;font-size:12.5px;padding:10px 14px;cursor:pointer;white-space:nowrap;transition:opacity .12s}
#mobile-app .alert-btn:disabled{opacity:.6;cursor:default}
#mobile-app .alert-off{border:1.5px solid var(--line);background:#fff;color:var(--sub);border-radius:12px;font:inherit;font-weight:700;font-size:12px;padding:8px 12px;cursor:pointer;white-space:nowrap}
#mobile-app .alert-select{border:1.5px solid var(--line);background:#fff;color:var(--c1);border-radius:12px;font:inherit;font-weight:700;font-size:12.5px;padding:8px 10px;cursor:pointer;outline:none;max-width:150px}
#mobile-app .modal-ov{position:fixed;inset:0;background:rgba(40,25,10,.45);z-index:60;display:flex;align-items:flex-end;justify-content:center;animation:mfade .2s ease}
@media(min-width:560px){#mobile-app .modal-ov{align-items:center}}
#mobile-app .modal{background:var(--card);border-radius:22px 22px 0 0;width:100%;max-width:560px;max-height:86dvh;overflow-y:auto;padding:20px;position:relative;animation:mup .25s ease}
#mobile-app .modal{padding-bottom:calc(20px + env(safe-area-inset-bottom, 0px))}
@media (vertical-viewport-segments: 2){#mobile-app .modal{max-height:calc(100dvh - env(viewport-segment-top 0 1) - 8px)}}
@media(min-width:560px){#mobile-app .modal{border-radius:22px}}
@keyframes mup{from{transform:translateY(24px);opacity:0}}
@keyframes mfade{from{opacity:0}}
#mobile-app .modal-x{position:absolute;top:12px;inset-inline-end:14px;border:0;background:var(--cream);color:var(--sub);width:30px;height:30px;border-radius:50%;font-size:13px;cursor:pointer}
#mobile-app .modal-head{display:flex;align-items:center;gap:12px;margin-bottom:10px;padding-inline-end:36px}
#mobile-app .modal-carrier{font-weight:800;font-size:15px}
#mobile-app .modal-name{font-size:13px;color:var(--sub);font-weight:700}
#mobile-app .modal-price{font-weight:800;font-size:22px;margin-bottom:12px}
#mobile-app .modal-list{list-style:none;display:flex;flex-direction:column;gap:7px;margin-bottom:12px}
#mobile-app .modal-list li{font-size:13px;line-height:1.5;padding-inline-start:18px;position:relative;color:var(--ink)}
#mobile-app .modal-list li::before{content:"✓";position:absolute;inset-inline-start:0;color:var(--down);font-weight:800}
#mobile-app .modal-info{background:var(--bg);border:1px solid var(--line);border-radius:14px;padding:12px 14px;font-size:12.5px;line-height:1.65;color:var(--sub);margin-bottom:12px;display:flex;flex-direction:column;gap:4px}
#mobile-app .modal-info a{color:var(--c1);font-weight:700}
#mobile-app .modal-terms{display:inline-block;font-size:13px;font-weight:700;color:var(--c1);text-decoration:underline;margin-bottom:4px}
#mobile-app .trust{text-align:center;font-size:12px;color:var(--sub);font-weight:600;line-height:1.6;padding:4px 18px}
#mobile-app .trust b{color:var(--ink)}
#mobile-app footer{padding:18px 16px 30px;text-align:center}
#mobile-app .powered{font-size:12.5px;color:var(--sub);font-weight:600}
#mobile-app .powered b{color:var(--ink)}
#mobile-app .freepill{display:inline-block;margin-bottom:8px;font-size:11.5px;font-weight:800;letter-spacing:.4px;color:var(--down-text);background:#e3f3e9;border-radius:999px;padding:4px 12px}
#mobile-app .disclaim{font-size:11px;color:var(--muted);margin-top:8px;line-height:1.5;max-width:48ch;margin-inline:auto}
#mobile-app .splash{min-height:50vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;color:var(--c1);text-align:center;padding:30px}
#mobile-app .spin{width:34px;height:34px;border-radius:50%;border:3px solid color-mix(in srgb,var(--c1),transparent 78%);border-top-color:var(--c1);animation:mspin .8s linear infinite}
@keyframes mspin{to{transform:rotate(360deg)}}
#mobile-app .reveal{animation:mreveal .35s ease both}
@keyframes mreveal{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
#mobile-app .bell-btn{display:inline-flex;align-items:center;justify-content:center;border:1.5px solid var(--line);background:#fff;color:var(--c1);border-radius:11px;cursor:pointer;padding:9px 11px;transition:all .15s;flex:none}
#mobile-app .bell-btn:hover{border-color:var(--c2)}
#mobile-app .bell-btn.sm{padding:6px 8px;border-radius:9px}
#mobile-app .bell-btn.sm svg{width:15px;height:15px}
#mobile-app .rem-opt{border:1.5px solid var(--line);border-radius:14px;padding:12px 14px;margin-bottom:10px;transition:all .15s}
#mobile-app .rem-opt.on{border-color:var(--c1);background:var(--cream)}
#mobile-app .rem-opt-head{display:flex;gap:10px;align-items:flex-start;font-weight:800;font-size:14px;line-height:1.35}
#mobile-app .rem-opt-head input{margin-top:2px;accent-color:var(--c1);width:16px;height:16px;flex:none}
#mobile-app .rem-opt-sub{font-size:12.5px;font-weight:600;color:var(--sub);margin-top:4px;line-height:1.5;padding-inline-start:26px}
#mobile-app .rem-ext{margin-top:10px;padding-inline-start:26px;display:flex;flex-direction:column;gap:9px}
#mobile-app .rem-row{display:flex;gap:8px;flex-wrap:wrap}
#mobile-app .rem-field{display:flex;flex-direction:column;gap:4px;flex:1;min-width:145px}
#mobile-app .rem-field label{font-size:12px;font-weight:700;color:var(--c1)}
#mobile-app .rem-input{width:100%;border:1.6px solid var(--line);background:var(--bg);border-radius:12px;padding:10px 12px;font:inherit;font-size:14px;font-weight:600;color:var(--ink);outline:none}
#mobile-app .rem-input:focus-visible{border-color:var(--c1);outline:3px solid var(--c1);outline-offset:2px}
#mobile-app .rem-check{display:flex;align-items:center;gap:8px;font-size:12.5px;font-weight:700;cursor:pointer}
#mobile-app .rem-check input{accent-color:var(--c1);width:15px;height:15px;flex:none}
#mobile-app .rem-hint{font-size:11.5px;color:var(--muted);font-weight:600;margin-top:4px}
#mobile-app .rem-err{color:var(--warn);font-size:12.5px;font-weight:700;margin-top:8px}
#mobile-app .rem-submit{width:100%;border:0;border-radius:12px;cursor:pointer;background:var(--c1);color:#fff;font:inherit;font-weight:800;font-size:14px;padding:12px 16px;margin-top:12px;transition:opacity .12s}
#mobile-app .rem-submit:disabled{opacity:.6;cursor:default}
#mobile-app .rem-privacy{font-size:11px;color:var(--muted);font-weight:600;margin-top:10px;line-height:1.5;text-align:center}
#mobile-app .rem-privacy a{text-decoration:underline}
#mobile-app .rem-ok{text-align:center;padding:14px 4px 4px}
#mobile-app .rem-ok-ic{width:52px;height:52px;border-radius:50%;background:#e3f3e9;color:#246b43;display:flex;align-items:center;justify-content:center;margin:0 auto 12px;font-size:24px}
#mobile-app .rem-ok b{display:block;font-size:16px;margin-bottom:5px}
#mobile-app .rem-ok span{font-size:13px;color:var(--sub);font-weight:600}
`

// Read a URL/query param at first render (SPA-only page, so window is defined).
function _initParam(key) {
  try { return new URLSearchParams(window.location.search).get(key) } catch { return null }
}

const PUSH_SUPPORTED = typeof window !== 'undefined' &&
  'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

function urlB64ToUint8Array(s) {
  const pad = '='.repeat((4 - (s.length % 4)) % 4)
  const b64 = (s + pad).replace(/-/g, '+').replace(/_/g, '/')
  const raw = window.atob(b64)
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)))
}

const BellIcon = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" /><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
  </svg>
)

// Carrier tile: real logo from public/logos (CARRIER_LOGOS) on a white chip with
// a brand-colored ring; falls back to a colored 2-letter monogram.
function CarrierLogo({ carrier, size }) {
  const [err, setErr] = useState(false)
  const src = CARRIER_LOGOS[carrier]
  const color = getCarrierColor(carrier)
  const style = size ? { width: size, height: size } : undefined
  if (src && !err) {
    return (
      <div className="pchip logo" style={{ borderColor: color, ...style }}>
        <img src={src} alt="" loading="lazy" onError={() => setErr(true)} />
      </div>
    )
  }
  return <div className="pchip" style={{ background: color, ...style }}>{(carrierLabel(carrier) || carrier).slice(0, 2)}</div>
}

// GB headline for a normalized feed plan (server already folded 10000→unlimited
// and flagged the voice-only kosher rows).
function gbLabel(p, t) {
  if (p.voice_only) return t.noData
  if (p.unlimited || p.data_gb == null) return t.unlimited
  if (p.data_gb < 1) return `${Math.round(p.data_gb * 1024)}MB`
  return `${(+p.data_gb).toLocaleString()}GB`
}

// "מחיר יורד? נעדכן" — one domestic alert per device, keyed carrier-or-all.
// Re-subscribing MOVES the alert (server UPSERTs by endpoint).
function PriceAlertCard({ t, lang, meta, carriers }) {
  const [status, setStatus] = useState('idle') // idle | busy | on | denied | error
  const [carrier, setCarrier] = useState('all')
  useEffect(() => {
    let alive = true
    if (!PUSH_SUPPORTED) return undefined
    try {
      if (localStorage.getItem('mobile_push_carrier') && Notification.permission === 'granted') {
        navigator.serviceWorker.getRegistration()
          .then((reg) => reg && reg.pushManager.getSubscription())
          .then((sub) => { if (alive && sub) setStatus('on') })
          .catch(() => {})
      }
    } catch { /* ignore */ }
    return () => { alive = false }
  }, [])

  if (!PUSH_SUPPORTED) return null

  const subscribe = async () => {
    setStatus('busy')
    try {
      const perm = await Notification.requestPermission()
      if (perm !== 'granted') { setStatus('denied'); return }
      const reg = await navigator.serviceWorker.getRegistration()
      if (!reg) throw new Error('no service worker')
      let sub = await reg.pushManager.getSubscription()
      if (!sub) {
        const { publicKey } = await api.getVapidKey()
        if (!publicKey) throw new Error('no vapid key')
        sub = await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlB64ToUint8Array(publicKey),
        })
      }
      await api.mobilePushSubscribe(sub.toJSON(), carrier, lang, meta)
      try { localStorage.setItem('mobile_push_carrier', carrier) } catch { /* ignore */ }
      setStatus('on')
    } catch { setStatus('error') }
  }

  const unsubscribe = async () => {
    setStatus('busy')
    try {
      const reg = await navigator.serviceWorker.getRegistration()
      const sub = reg && await reg.pushManager.getSubscription()
      if (sub) {
        await api.mobilePushUnsubscribe(sub.endpoint).catch(() => {})
        await sub.unsubscribe().catch(() => {})
      }
    } catch { /* ignore */ }
    try { localStorage.removeItem('mobile_push_carrier') } catch { /* ignore */ }
    setStatus('idle')
  }

  if (status === 'on') {
    return (
      <section className="card alertcard reveal">
        <div className="alert-ic ok"><BellIcon /></div>
        <div className="alert-tx">
          <b>{t.alertOn}</b>
          <span>{t.alertOnSub}</span>
        </div>
        <button type="button" className="alert-off" onClick={unsubscribe}>{t.alertOff}</button>
      </section>
    )
  }
  return (
    <section className="card alertcard reveal">
      <div className="alert-ic"><BellIcon /></div>
      <div className="alert-tx">
        <b>{t.alertTitle}</b>
        <span>{status === 'denied' ? t.alertDenied : status === 'error' ? t.alertErr : t.alertSub}</span>
      </div>
      <select className="alert-select" value={carrier} onChange={(e) => setCarrier(e.target.value)} aria-label={t.byCarrier}>
        <option value="all">{t.alertAll}</option>
        {(carriers || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <button type="button" className="alert-btn" onClick={subscribe} disabled={status === 'busy'}>
        {status === 'busy' ? t.alertBusy : t.alertBtn}
      </button>
    </section>
  )
}

// Full-details bottom sheet: every benefit bullet + the __info__ terms blob
// (lines shaped "label|https://…" become links, mirroring PlanCard) + the
// terms-PDF link. Works for both domestic (normalized feed) and roaming rows.
function DetailsModal({ plan, t, onClose }) {
  const boxRef = useRef(null)
  useDialogFocus(boxRef, onClose)
  if (!plan) return null
  const infoLines = (plan.info || '').split('\n').map((l) => l.trim()).filter(Boolean)
  return (
    <div className="modal-ov" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-labelledby="dm-title" ref={boxRef} tabIndex={-1}>
        <button type="button" className="modal-x" onClick={onClose} aria-label={t.close}>✕</button>
        <div className="modal-head">
          <CarrierLogo carrier={plan.carrier} />
          <div>
            <h2 className="modal-carrier" id="dm-title"><bdi>{carrierLabel(plan.carrier)}</bdi> - <bdi>{plan.plan_name}</bdi></h2>
            <div className="modal-name" aria-hidden="true"><bdi>{plan.plan_name}</bdi></div>
          </div>
        </div>
        {plan.price != null && <div className="modal-price" dir="ltr">₪{fmtNum(plan.price)}</div>}
        {(plan.extras || []).length > 0 && (
          <ul className="modal-list">
            {plan.extras.map((e, i) => <li key={i}><bdi>{e}</bdi></li>)}
          </ul>
        )}
        {infoLines.length > 0 && (
          <div className="modal-info">
            {infoLines.map((ln, i) => {
              const m = ln.match(/^(.*)\|(https?:\/\/\S+)\s*$/)
              return m
                ? <div key={i}><a href={m[2]} target="_blank" rel="noopener noreferrer">{(m[1] || m[2]).trim()}</a></div>
                : <div key={i}>{ln}</div>
            })}
          </div>
        )}
        {plan.terms_url && (
          <a className="modal-terms" href={plan.terms_url} target="_blank" rel="noopener noreferrer">{t.terms}</a>
        )}
      </div>
    </div>
  )
}

// Email/WhatsApp reminder signup for one plan: (1) a similar plan at a better
// price elsewhere, (2) an end-date reminder with optional retention offers.
// planType 'domestic' | 'roaming' | 'content' switches the copy (t.remByType)
// and what the server validates against; for 'content', plan_name carries the
// service name. Server snapshots price/data from the live data of the type;
// contact details go only to /api/mobile/reminders (see privacy policy).
function ReminderModal({ plan, planType = 'domestic', t, lang, meta, onClose }) {
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [paid, setPaid] = useState('')
  // Nothing is pre-ticked (Privacy Protection Authority guidance + Communications
  // Law s.30A: consent must be an active choice per purpose).
  const [wantDeal, setWantDeal] = useState(false)
  const [wantEnd, setWantEnd] = useState(false)
  const [endDate, setEndDate] = useState('')
  const [daysBefore, setDaysBefore] = useState(7)
  const [offers, setOffers] = useState(false)
  const [consent, setConsent] = useState(false)
  const [marketing, setMarketing] = useState(false)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null) // channel string after success
  const [err, setErr] = useState(null)
  const boxRef = useRef(null)
  useDialogFocus(boxRef, onClose)

  const todayISO = new Date().toISOString().slice(0, 10)

  // Per-type copy overrides; anything not overridden falls back to the
  // domestic strings.
  const ov = t.remByType?.[planType] || {}
  const tx = {
    opt1: ov.opt1 || t.remOpt1, opt1Sub: ov.opt1Sub || t.remOpt1Sub,
    opt2: ov.opt2 || t.remOpt2, opt2Sub: ov.opt2Sub || t.remOpt2Sub,
    endDate: ov.endDate || t.remEndDate,
  }
  const showPaid = !ov.hidePaid

  const submit = async (e) => {
    e.preventDefault()
    const kinds = [...(wantDeal ? ['better_deal'] : []), ...(wantEnd ? ['plan_end'] : [])]
    const em = email.trim(), ph = phone.trim()
    if (!kinds.length) { setErr(t.remErrKinds); return }
    if (!em && !ph) { setErr(t.remErrContact); return }
    if (wantEnd && (!endDate || endDate < todayISO)) { setErr(t.remErrDate); return }
    if (!consent) { setErr(t.remErrConsent); return }
    setErr(null)
    setBusy(true)
    try {
      const paidNum = Number(paid)
      await api.mobileReminderSubscribe({
        email: em || undefined,
        phone: ph || undefined,
        paid_price: showPaid && paid && Number.isFinite(paidNum) && paidNum > 0 ? paidNum : undefined,
        kinds,
        plan_type: planType,
        carrier: plan.carrier,
        plan_name: plan.plan_name,
        end_date: wantEnd ? endDate : undefined,
        remind_days_before: wantEnd ? daysBefore : undefined,
        include_offers: wantEnd ? offers : undefined,
        consent: true,
        consent_version: CONSENT_TEXT_VERSION,
        marketing_ok: marketing,
        lang,
        ...meta,
      })
      setDone(em && ph ? t.remOkBoth : em ? t.remOkEmail : t.remOkWa)
    } catch {
      setErr(t.remErr)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modal-ov" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-labelledby="rm-title" ref={boxRef} tabIndex={-1}>
        <button type="button" className="modal-x" onClick={onClose} aria-label={t.close}>✕</button>
        <div className="modal-head">
          <CarrierLogo carrier={plan.carrier} />
          <div>
            <h2 className="modal-carrier" id="rm-title">{t.remTitle}</h2>
            <div className="modal-name"><bdi>{carrierLabel(plan.carrier)} - {plan.plan_name}</bdi></div>
          </div>
        </div>
        {done ? (
          <div className="rem-ok reveal" role="status">
            <div className="rem-ok-ic" aria-hidden="true">✓</div>
            <b>{t.remOkTitle}</b>
            <span>{done}</span>
          </div>
        ) : (
          <form onSubmit={submit} noValidate>
            <p style={{ fontSize: 13, color: 'var(--sub)', fontWeight: 600, lineHeight: 1.5, marginBottom: 14 }}>{t.remSub}</p>

            <div className={`rem-opt${wantDeal ? ' on' : ''}`}>
              <div className="rem-opt-head">
                <input type="checkbox" id="rem-opt1" checked={wantDeal} onChange={(e) => setWantDeal(e.target.checked)}
                  aria-describedby="rem-opt1-sub" />
                <label htmlFor="rem-opt1">{tx.opt1}</label>
              </div>
              <div className="rem-opt-sub" id="rem-opt1-sub">{tx.opt1Sub}</div>
            </div>

            <div className={`rem-opt${wantEnd ? ' on' : ''}`}>
              <div className="rem-opt-head">
                <input type="checkbox" id="rem-opt2" checked={wantEnd} onChange={(e) => setWantEnd(e.target.checked)}
                  aria-describedby="rem-opt2-sub" />
                <label htmlFor="rem-opt2">{tx.opt2}</label>
              </div>
              <div className="rem-opt-sub" id="rem-opt2-sub">{tx.opt2Sub}</div>
              {wantEnd && (
                <div className="rem-ext">
                  <div className="rem-row">
                    <div className="rem-field">
                      <label htmlFor="rem-end">{tx.endDate}</label>
                      <input id="rem-end" className="rem-input" type="date" min={todayISO}
                        value={endDate} onChange={(e) => setEndDate(e.target.value)} />
                    </div>
                    <div className="rem-field">
                      <label htmlFor="rem-days">{t.remWhen}</label>
                      <select id="rem-days" className="rem-input" value={daysBefore}
                        onChange={(e) => setDaysBefore(Number(e.target.value))}>
                        {t.remDays.map((o) => <option key={o.v} value={o.v}>{o.l}</option>)}
                      </select>
                    </div>
                  </div>
                  <label className="rem-check">
                    <input type="checkbox" checked={offers} onChange={(e) => setOffers(e.target.checked)} />
                    <span>{t.remOffers}</span>
                  </label>
                </div>
              )}
            </div>

            <div className="rem-row" style={{ marginTop: 14 }}>
              <div className="rem-field">
                <label htmlFor="rem-email">{t.remEmail}</label>
                <input id="rem-email" className="rem-input" type="email" dir="ltr" value={email}
                  placeholder="you@mail.com" autoComplete="email"
                  onChange={(e) => setEmail(e.target.value)} />
              </div>
              <div className="rem-field">
                <label htmlFor="rem-phone">{t.remPhone}</label>
                <input id="rem-phone" className="rem-input" type="tel" dir="ltr" value={phone}
                  placeholder="050-1234567" autoComplete="tel"
                  onChange={(e) => setPhone(e.target.value)} />
              </div>
            </div>
            <div className="rem-hint">{t.remContactHint}</div>

            {showPaid && (
              <div className="rem-field" style={{ marginTop: 12 }}>
                <label htmlFor="rem-paid">{t.remPaid}</label>
                <input id="rem-paid" className="rem-input" type="number" dir="ltr" inputMode="decimal"
                  min="5" max="500" step="0.1" value={paid} placeholder="₪"
                  onChange={(e) => setPaid(e.target.value)} />
                <div className="rem-hint" style={{ marginTop: 2 }}>{t.remPaidHint}</div>
              </div>
            )}

            <label className="rem-check" style={{ marginTop: 14, alignItems: 'flex-start' }}>
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} aria-required="true" style={{ marginTop: 2 }} />
              <span>{t.remConsent}</span>
            </label>
            <label className="rem-check" style={{ marginTop: 8, alignItems: 'flex-start' }}>
              <input type="checkbox" checked={marketing} onChange={(e) => setMarketing(e.target.checked)} style={{ marginTop: 2 }} />
              <span>{t.remMarketing}</span>
            </label>

            {err && <div className="rem-err" role="alert">{err}</div>}
            <button type="submit" className="rem-submit" disabled={busy}>
              {busy ? t.remBusy : t.remSubmit}
            </button>
            <div className="rem-privacy">
              {t.remPrivacy}{' '}
              <a href={`/privacy${lang === 'en' ? '?lang=en' : ''}`} target="_blank" rel="noopener noreferrer"
                style={{ color: 'var(--c1)' }}>{t.privacyL}</a>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}

const TABS = ['domestic', 'bill', 'roaming', 'content', 'coverage']

const COV_TECHS = ['5G', '4G', '3G', '2G']
const COV_RANK = { covered: 0, fringe: 1, likely_none: 2, no_data: 3, host_unknown: 4 }
const COV_TONE = { covered: 'ok', fringe: 'warn', likely_none: 'bad', no_data: 'mute', host_unknown: 'mute' }

// '2026-12-04T14:09:54+00:00' -> '04.12.2026'
function covDate(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '')
  return m ? `${m[3]}.${m[2]}.${m[1]}` : ''
}

/* Coverage tab: address (or device location) -> /api/mobile/coverage, shown
   per carrier through its host network. An estimate from the government
   registry of active sites, said so under every result. Nothing about the
   visitor is stored; the beacon carries no address. */
function CoverageTab({ t, onCarrier, track, initialAddr, onAddr }) {
  const c = t.cov
  const [addr, setAddr] = useState(initialAddr || '')
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(() => Boolean(initialAddr))

  // State is only set in the promise callbacks (safe to call from the effect).
  const fetchCov = (query) => api.mobileCoverage(query)
    .then((d) => { setRes(d); setErr('') })
    .catch((e) => { setRes(null); setErr(c.err[e.message] || c.err.generic) })
    .finally(() => setBusy(false))

  const run = (query) => {
    setBusy(true)
    setErr('')
    track()
    fetchCov(query)
  }

  useEffect(() => {
    if (initialAddr) { track(); fetchCov({ address: initialAddr }) }
    // once, for a deep link (?tab=coverage&addr=...)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const submit = (e) => {
    e.preventDefault()
    const q = addr.trim()
    if (!q) return
    onAddr(q)
    run({ address: q })
  }

  const locate = () => {
    if (!navigator.geolocation) { setErr(c.err.noGeo); return }
    setBusy(true)
    setErr('')
    navigator.geolocation.getCurrentPosition(
      (pos) => { setAddr(''); onAddr(''); run({ lat: pos.coords.latitude.toFixed(5), lon: pos.coords.longitude.toFixed(5) }) },
      () => { setBusy(false); setErr(c.err.locate) },
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }

  const dist = (m) => (m < 1000
    ? c.m.replace('{n}', String(Math.round(m / 10) * 10))
    : c.km.replace('{n}', (m / 1000).toFixed(1)))

  const rows = res
    ? Object.entries(res.carriers || {}).sort((a, b) => (COV_RANK[a[1].status] ?? 9) - (COV_RANK[b[1].status] ?? 9))
    : []
  const updated = covDate(res && res.data_updated)

  return (
    <section className="reveal">
      <h2 className="sec">{c.title}</h2>
      <p style={{ fontSize: 13, color: 'var(--sub)', fontWeight: 600, marginTop: -6, marginBottom: 12 }}>{c.sub}</p>
      <div className="card">
        <form onSubmit={submit} role="search">
          <label htmlFor="cov-addr" className="cov-lbl">{c.label}</label>
          <input id="cov-addr" className="cov-in" type="search" value={addr} maxLength={200}
            placeholder={c.placeholder} autoComplete="street-address" onChange={(e) => setAddr(e.target.value)} />
          <div className="cov-btns">
            <button type="submit" className="get" disabled={busy || !addr.trim()}>{c.check}</button>
            <button type="button" className="cov-ghost" onClick={locate} disabled={busy}>{c.locate}</button>
          </div>
        </form>
        <div className="cov-ex">
          <span>{c.examples}</span>
          {c.ex.map((x) => (
            <button key={x} type="button" disabled={busy} onClick={() => { setAddr(x); onAddr(x); run({ address: x }) }}>{x}</button>
          ))}
        </div>
      </div>

      <div aria-live="polite">
        {busy && <div className="splash" role="status" style={{ minHeight: 160 }}><div className="spin" aria-hidden="true" /><div style={{ fontWeight: 700 }}>{c.checking}</div></div>}
        {!busy && err && <div className="card cov-err" role="alert">{err}</div>}
      </div>

      {!busy && res && (
        <div className="card" style={{ marginTop: 12 }}>
          <div className="cov-where">
            <div style={{ minWidth: 0 }}>
              <div className="cov-small">{c.checkedFor}</div>
              <div className="cov-place"><bdi>{res.address || `${res.lat.toFixed(5)}, ${res.lon.toFixed(5)}`}</bdi></div>
            </div>
            <a href={`https://www.openstreetmap.org/?mlat=${res.lat}&mlon=${res.lon}#map=15/${res.lat}/${res.lon}`}
              target="_blank" rel="noopener noreferrer" className="cov-small" style={{ whiteSpace: 'nowrap', flex: 'none' }}>{c.map}</a>
          </div>
          {rows.map(([id, r]) => {
            const net = r.host_network && res.networks ? res.networks[r.host_network] : null
            return (
              <div className="cov-row" key={id}>
                <div className="cov-head">
                  <CarrierLogo carrier={id} size={36} />
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div className="cov-name"><bdi>{carrierLabel(id)}</bdi></div>
                    <div className="cov-small">
                      {r.host_choice
                        ? c.choice.replace('{nets}', r.host_networks.map(carrierLabel).join(c.or))
                        : r.host_network
                        ? (r.host_network === id ? c.own : c.on.replace('{net}', carrierLabel(r.host_network)))
                        : c.unknown}
                    </div>
                    {r.host_choice && r.per_host && (
                      <div className="cov-small">
                        {r.host_networks.map((h) => `${carrierLabel(h)}: ${c.status[r.per_host[h]?.status] || ''}`).join(' · ')}
                      </div>
                    )}
                  </div>
                  <span className={`cov-pill ${COV_TONE[r.status] || 'mute'}`}>{c.status[r.status] || r.status}</span>
                </div>
                {net && (
                  <div className="cov-techs">
                    {COV_TECHS.map((tech) => {
                      const bt = (net.by_tech && net.by_tech[tech]) || {}
                      const lvl = bt.level || 'not_seen'
                      return (
                        <span key={tech} className={`cov-tech ${lvl}`}
                          title={bt.nearest_m != null ? c.nearest.replace('{d}', dist(bt.nearest_m)) : undefined}>
                          <b dir="ltr">{tech}</b> {c.level[lvl]}
                        </span>
                      )
                    })}
                  </div>
                )}
                {net && r.status !== 'host_unknown' && (
                  <button type="button" className="cov-link" onClick={() => onCarrier({ carrier: id })}>
                    {c.goto.replace('{carrier}', carrierLabel(id))} ↗
                  </button>
                )}
              </div>
            )
          })}
          <p className="cov-small" style={{ marginTop: 10 }}>{c.shared}</p>
        </div>
      )}

      {!busy && res && (
        <p className="cov-note">{c.note} {updated ? c.updated.replace('{d}', updated) + ' ' : ''}{c.source}</p>
      )}
    </section>
  )
}

export default function MobileComparePage() {
  const [params, setParams] = useSearchParams()
  // A signed-in MOCA user (opened from the profile menu) gets a way back to
  // the dashboard; the public never sees it.
  const { user } = useAuth()
  // Language shares the consumer-pages preference key (esim_lang) so the eSIM
  // page, the legal pages and this page stay in one language across visits.
  const [lang, setLang] = useState(() => {
    const wanted = _initParam('lang')
    if (['he', 'en'].includes(wanted)) return wanted
    try { const s = localStorage.getItem('esim_lang'); if (['he', 'en'].includes(s)) return s } catch { /* ignore */ }
    return 'he'
  })
  const [tab, setTab] = useState(() => (TABS.includes(_initParam('tab')) ? _initParam('tab') : 'domestic'))
  // The bill tab stays mounted (hidden) once opened, so its result survives a
  // visit to the coverage or roaming tab it links to.
  const [billOpened, setBillOpened] = useState(() => _initParam('tab') === 'bill')
  const [data, setData] = useState(null)          // /api/mobile/compare payload
  const [abroad, setAbroad] = useState(null)      // roaming rows (normalized), null = not fetched
  const [content, setContent] = useState(null)    // content-services rows
  const [detail, setDetail] = useState(null)      // plan in the details modal
  const [remindFor, setRemindFor] = useState(null) // { plan, type } in the reminder-signup modal

  // Domestic filters
  const [budget, setBudget] = useState('all')
  const [gbTier, setGbTier] = useState('all')
  const [gen, setGen] = useState('all')
  const [facetsOn, setFacetsOn] = useState(() => new Set())
  const [selCarriers, setSelCarriers] = useState(() => new Set())
  const [sort, setSort] = useState('price_asc')
  // Roaming filters
  const [roamQ, setRoamQ] = useState('')
  const [roamCarrier, setRoamCarrier] = useState('all')

  // Anonymous analytics: per-session token + acquisition source + campaign tag.
  const [campaign] = useState(() => _initParam('campaign') || _initParam('utm_campaign') || _initParam('utm_source') || '')
  const [sid] = useState(() => {
    try {
      let s = sessionStorage.getItem('mobile_sid')
      if (!s) { s = Math.random().toString(36).slice(2) + Date.now().toString(36); sessionStorage.setItem('mobile_sid', s) }
      return s
    } catch { return '' }
  })
  const acq = useMemo(() => {
    let ref = ''
    try { ref = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, '') : '' } catch { /* ignore */ }
    return { src: _initParam('utm_source') || ref || 'direct', referrer: ref }
  }, [])
  const viewedRef = useRef(false)

  const t = T[lang] || T.he

  // Main domestic feed, once on mount.
  useEffect(() => {
    let alive = true
    api.getMobileCompare()
      .then((d) => { if (alive) setData(d && Array.isArray(d.plans) ? d : { plans: [], carriers: [] }) })
      .catch(() => { if (alive) setData({ plans: [], carriers: [] }) })
    return () => { alive = false }
  }, [])

  // Roaming rows arrive raw from /api/abroad-plans — extract the __info__ blob
  // into .info (like the server does for domestic) so DetailsModal is uniform.
  useEffect(() => {
    if (tab !== 'roaming' || abroad !== null) return
    let alive = true
    api.getAbroadPlans()
      .then((rows) => {
        if (!alive) return
        setAbroad((Array.isArray(rows) ? rows : []).map((p) => {
          let info = null
          const vis = []
          for (const e of p.extras || []) {
            if (typeof e === 'string' && e.startsWith('__info__|')) info = e.split('|').slice(1).join('|')
            else vis.push(e)
          }
          return { ...p, extras: vis, info, terms_url: p.terms_url || p.url || null }
        }))
      })
      .catch(() => { if (alive) setAbroad([]) })
    return () => { alive = false }
  }, [tab, abroad])

  useEffect(() => {
    if (tab !== 'content' || content !== null) return
    let alive = true
    api.getContentPlans()
      .then((rows) => { if (alive) setContent(Array.isArray(rows) ? rows : []) })
      .catch(() => { if (alive) setContent([]) })
    return () => { alive = false }
  }, [tab, content])

  // Anonymous page-view beacon, once per mount (ref-guarded against StrictMode).
  useEffect(() => {
    if (viewedRef.current) return
    viewedRef.current = true
    api.trackMobile({ type: 'page_view', sid, tab, src: acq.src, campaign, lang,
      referrer: acq.referrer || undefined })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Document direction/lang/title (standalone full-page experience).
  useEffect(() => {
    const html = document.documentElement
    const prevDir = html.dir, prevLang = html.lang, prevTitle = document.title
    html.dir = t.dir
    html.lang = lang
    document.title = lang === 'he'
      ? 'השוואת חבילות סלולר בישראל - כל המפעילים במקום אחד | MOCA'
      : 'Compare mobile plans in Israel - all carriers in one place | MOCA'
    return () => { html.dir = prevDir; html.lang = prevLang; document.title = prevTitle }
  }, [lang, t.dir])

  // SEO: the SPA shell's canonical points at the site root — rewrite it to a
  // self-referencing apex URL + a page-specific description (same fix as
  // /esim-deals; the prerendered mobile.html shell carries these in raw HTML).
  useEffect(() => {
    const CANON = `${SITE_ORIGIN}/mobile-deals`
    const DESC = lang === 'he'
      ? 'השוואת מחירים חינמית של חבילות סלולר בישראל, בלי הרשמה. מחירים, נפחי גלישה, 5G והטבות מכל 10 המפעילים, מתעדכן פעמיים ביום.'
      : 'Free comparison of Israeli mobile plans, no sign-up. Prices, data, 5G and perks across all 10 carriers, refreshed twice a day.'
    const head = document.head

    let canon = head.querySelector('link[rel="canonical"]')
    const madeCanon = !canon
    const prevHref = canon ? canon.getAttribute('href') : null
    if (!canon) { canon = document.createElement('link'); canon.rel = 'canonical'; head.appendChild(canon) }
    canon.setAttribute('href', CANON)

    let desc = head.querySelector('meta[name="description"]')
    const madeDesc = !desc
    const prevDesc = desc ? desc.getAttribute('content') : null
    if (!desc) { desc = document.createElement('meta'); desc.setAttribute('name', 'description'); head.appendChild(desc) }
    desc.setAttribute('content', DESC)

    return () => {
      if (madeCanon) canon.remove()
      else if (prevHref != null) canon.setAttribute('href', prevHref)
      if (madeDesc) desc.remove()
      else if (prevDesc != null) desc.setAttribute('content', prevDesc)
    }
  }, [lang])

  const switchLang = () => {
    const nl = t.otherLang
    setLang(nl)
    try { localStorage.setItem('esim_lang', nl) } catch { /* ignore */ }
  }

  const pickTab = (v) => {
    if (v === tab) return
    setTab(v)
    if (v === 'bill') setBillOpened(true)
    setDetail(null)
    api.trackMobile({ type: 'tab_pick', sid, tab: v, src: acq.src, campaign, lang })
    const next = new URLSearchParams(params)
    if (v === 'domestic') next.delete('tab'); else next.set('tab', v)
    if (v !== 'coverage') next.delete('addr')
    setParams(next, { replace: true })
  }

  const toggleFacet = (v) => setFacetsOn((prev) => {
    const next = new Set(prev)
    if (next.has(v)) next.delete(v); else next.add(v)
    return next
  })
  const toggleCarrier = (id) => setSelCarriers((prev) => {
    const next = new Set(prev)
    if (next.has(id)) next.delete(id); else next.add(id)
    return next
  })

  const openCarrier = (p, fromTab) => {
    api.trackMobile({ type: 'carrier_click', sid, carrier: p.carrier, tab: fromTab, src: acq.src, campaign, lang })
    const url = CARRIER_HOME_URLS[p.carrier]
    if (url) window.open(url, '_blank', 'noopener')
  }

  // Cross-link to the eSIM consumer page. RELATIVE on the shared SPA hosts
  // (apex path / netlify domain / localhost dev) — a hardcoded absolute
  // mocaintel.com URL breaks whenever that domain is down. Only the future
  // mobile.* subdomain (whose catch-all serves THIS page for every path)
  // needs the absolute apex URL.
  const esimHref = (typeof window !== 'undefined' && window.location.hostname.startsWith('mobile.')
    ? 'https://mocaintel.com/esim-deals'
    : '/esim-deals') + (lang === 'en' ? '?lang=en' : '')

  const plansD = useMemo(() => data?.plans || [], [data])
  const carriers = data?.carriers || []

  // ── Domestic filter pipeline ─────────────────────────────────────────────
  const filtered = useMemo(() => {
    let rows = plansD
    // Voice-only kosher plans are hidden unless the kosher toggle is on —
    // keeps "cheapest" honest (a ₪10 no-data plan is not a cheap data plan).
    if (!facetsOn.has('kosher')) rows = rows.filter((p) => !p.voice_only)
    if (budget !== 'all') rows = rows.filter((p) => (p.price ?? 9999) <= budget)
    if (gbTier === 'unl') rows = rows.filter((p) => p.unlimited)
    else if (gbTier === '50') rows = rows.filter((p) => !p.unlimited && !p.voice_only && p.data_gb != null && p.data_gb <= 50)
    else if (gbTier === '200') rows = rows.filter((p) => !p.unlimited && p.data_gb != null && p.data_gb > 50 && p.data_gb <= 200)
    else if (gbTier === '1000') rows = rows.filter((p) => !p.unlimited && p.data_gb != null && p.data_gb > 200 && p.data_gb <= 1000)
    else if (gbTier === '1000+') rows = rows.filter((p) => !p.unlimited && p.data_gb != null && p.data_gb > 1000)
    if (gen === '5g') rows = rows.filter((p) => p.facets.five_g && !p.facets.five_g_priority)
    else if (gen === '5gp') rows = rows.filter((p) => p.facets.five_g_priority)
    if (facetsOn.has('roaming')) rows = rows.filter((p) => p.facets.roaming)
    if (facetsOn.has('esim')) rows = rows.filter((p) => p.facets.esim)
    if (facetsOn.has('apps')) rows = rows.filter((p) => p.facets.free_apps)
    if (facetsOn.has('kosher')) rows = rows.filter((p) => p.facets.kosher)
    if (selCarriers.size) rows = rows.filter((p) => selCarriers.has(p.carrier))
    return rows
  }, [plansD, budget, gbTier, gen, facetsOn, selCarriers])

  const gbVal = (p) => (p.unlimited ? Number.MAX_SAFE_INTEGER : (p.data_gb ?? -1))
  const list = useMemo(() => {
    const rows = [...filtered]
    if (sort === 'price_asc') rows.sort((a, b) => (a.price ?? 9999) - (b.price ?? 9999))
    else if (sort === 'price_desc') rows.sort((a, b) => (b.price ?? 0) - (a.price ?? 0))
    else if (sort === 'gb_desc') rows.sort((a, b) => (gbVal(b) - gbVal(a)) || ((a.price ?? 9999) - (b.price ?? 9999)))
    else if (sort === 'ppgb') rows.sort((a, b) => (a.price_per_gb ?? Infinity) - (b.price_per_gb ?? Infinity))
    return rows
  }, [filtered, sort])

  // Top picks: honest winners only — conditional-price and voice-only rows can't
  // headline (their advertised ₪ isn't the price a single line actually pays).
  const picks = useMemo(() => {
    if (!filtered.length) return []
    const honest = filtered.filter((p) => !p.voice_only && !p.price_conditional)
    const byPpgb = honest.filter((p) => p.price_per_gb != null).sort((a, b) => a.price_per_gb - b.price_per_gb)
    const byPrice = [...honest].sort((a, b) => (a.price ?? 9999) - (b.price ?? 9999))
    const unl = honest.filter((p) => p.unlimited).sort((a, b) => (a.price ?? 9999) - (b.price ?? 9999))
    const out = []
    const seen = new Set()
    const add = (p, b) => { if (p && !seen.has(p.id)) { seen.add(p.id); out.push({ p, b }) } }
    add(byPpgb[0], 0); add(byPrice[0], 1); add(unl[0], 2)
    return out
  }, [filtered])

  // ── Roaming filter pipeline ──────────────────────────────────────────────
  // The carriers spell the same country differently (ארה"ב / ארצות הברית,
  // מצרים / מצריים...), so a typed destination is resolved to canonical keys
  // (destKey) over every list first, then matched per plan by key.
  const roamView = useMemo(() => {
    if (!abroad) return { rows: [], total: 0, hit: null }
    let rows = abroad
    if (roamCarrier !== 'all') rows = rows.filter((p) => p.carrier === roamCarrier)
    const total = rows.length
    const q = roamQ.trim()
    let hit = null
    if (q) {
      const ql = q.toLowerCase()
      const keys = new Set()
      for (const p of abroad) {
        for (const c of (getCountriesForAbroadPlan(p)?.countries || [])) {
          if (c.includes(q) || destKey(c).toLowerCase().includes(ql)) keys.add(destKey(c))
        }
      }
      hit = new Map()
      rows = rows.filter((p) => {
        const c = (getCountriesForAbroadPlan(p)?.countries || []).find((x) => keys.has(destKey(x)))
        if (c) { hit.set(p, c); return true }
        if ((p.plan_name || '').includes(q)) return true
        return (p.extras || []).some((e) => String(e).includes(q))
      })
    }
    return { rows: [...rows].sort((a, b) => (a.price ?? 9999) - (b.price ?? 9999)), total, hit }
  }, [abroad, roamCarrier, roamQ])
  const roamList = roamView.rows

  const roamCarriers = useMemo(() => {
    const seen = []
    for (const p of abroad || []) if (!seen.includes(p.carrier)) seen.push(p.carrier)
    return seen
  }, [abroad])

  // ── Content services, grouped by service ─────────────────────────────────
  const contentByService = useMemo(() => {
    const NA = ['לא נמצא', 'שגיאה', 'לא זמין']
    const map = new Map()
    for (const p of content || []) {
      if (p.price && NA.some((v) => String(p.price).includes(v))) continue
      if (!map.has(p.service)) map.set(p.service, [])
      map.get(p.service).push(p)
    }
    return [...map.entries()]
  }, [content])

  const updated = data?.updated_at ? new Date(data.updated_at) : null
  const updatedStr = updated && !Number.isNaN(+updated)
    ? `${t.updated}: ${updated.toLocaleDateString(DATE_LOCALES[lang], { day: 'numeric', month: 'short' })} · ${updated.toLocaleTimeString(DATE_LOCALES[lang], { hour: '2-digit', minute: '2-digit' })}`
    : ''
  const badgeCls = ['b1', 'b2', 'b3']

  const minutesLine = (p) => {
    if (!p.minutes) return null
    const n = Number(String(p.minutes).replace(/[,\s]/g, ''))
    return Number.isFinite(n) && n > 0 ? `${n.toLocaleString()} ${t.minutesU}` : String(p.minutes)
  }

  // Shared card body for a domestic plan.
  const PlanCore = ({ p }) => (
    <>
      <div className="deal-row">
        <CarrierLogo carrier={p.carrier} />
        <div className="deal-info">
          <div className="deal-provider"><bdi>{carrierLabel(p.carrier)}</bdi></div>
          <div className="deal-name"><bdi>{p.plan_name}</bdi></div>
          <div className="deal-meta">
            <bdi>{gbLabel(p, t)}</bdi>
            {minutesLine(p) && <><span className="deal-sep" aria-hidden="true">·</span><bdi>{minutesLine(p)}</bdi></>}
            {p.price_per_gb != null && <><span className="deal-sep" aria-hidden="true">·</span><bdi dir="ltr">₪{fmtNum(p.price_per_gb)}{t.perGB}</bdi></>}
          </div>
        </div>
        <div className="deal-price">
          <div className="price-main" dir="ltr">₪{fmtNum(p.price)}</div>
          <div className="price-sub">{t.perMonth}</div>
          {p.promo_price != null && p.promo_months != null && (
            <div className="price-promo">
              {t.promoLine.replace('{m}', String(p.promo_months)).replace('{p}', fmtNum(p.promo_price))}
            </div>
          )}
        </div>
      </div>
      {(p.chips.length > 0 || p.price_conditional || p.voice_only) && (
        <div className="tags">
          {p.voice_only && <span className="tag warn">{t.voiceOnly}</span>}
          {p.price_conditional && <span className="tag warn" title={t.conditionalHint}>{t.conditional}<span style={SR}> - {t.conditionalHint}</span></span>}
          {p.chips.map((c, i) => <span className="tag" key={i}><bdi>{c}</bdi></span>)}
        </div>
      )}
      <div className="deal-bottom">
        <button type="button" className="get" onClick={() => openCarrier(p, 'domestic')} aria-label={`${t.goto.replace('{carrier}', carrierLabel(p.carrier))} (${t.external})`}>
          {t.goto.replace('{carrier}', carrierLabel(p.carrier))}
        </button>
        <button type="button" className="ghost" onClick={() => setDetail(p)} aria-label={`${t.details} - ${p.plan_name}`}>{t.details}</button>
        <button type="button" className="bell-btn" title={t.remBell} aria-label={`${t.remBell} - ${p.plan_name}`}
          onClick={() => setRemindFor({ plan: p, type: 'domestic' })}><BellIcon /></button>
      </div>
    </>
  )

  return (
    <div id="mobile-app" dir={t.dir}>
      <style>{CSS}</style>
      <div className="page">
        <a href="#mobile-main" className="skip">{t.skipL}</a>
        <header className="hero">
          <div className="hero-top">
            <div className="brand">
              <div className="bolt"><BoltMark size={22} /></div>
              <div>
                <div className="brand-name">MOCA</div>
                <div className="brand-tag">{t.brandTag}</div>
              </div>
            </div>
            <div className="hero-actions">
              {user && (
                <a className="back-dash" href="/home">
                  <span aria-hidden="true">{t.dir === 'rtl' ? '→' : '←'}</span> {t.dir === 'rtl' ? 'חזרה לדשבורד' : 'Back to dashboard'}
                </a>
              )}
              <button type="button" className="lang" onClick={switchLang} aria-label={t.toLangAria}>{t.other}</button>
            </div>
          </div>
          <h1>{t.heroTitle}</h1>
          <p>{t.heroSub}</p>
          <button type="button" className={`bill-cta${tab === 'bill' ? ' on' : ''}`}
            aria-pressed={tab === 'bill'} aria-label={`${t.billCtaQ} ${t.billCtaGo}`}
            onClick={() => pickTab('bill')}>
            <span className="bill-cta-ico" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M6 3h12v18l-3-2-3 2-3-2-3 2z" /><path d="M9 8h6M9 12h6M9 16h3" />
              </svg>
            </span>
            <span className="bill-cta-txt">
              <span className="bill-cta-q">{t.billCtaQ}</span>
              <span className="bill-cta-go">{t.billCtaGo}</span>
            </span>
            <span className="bill-cta-arr" aria-hidden="true">{t.dir === 'rtl' ? '←' : '→'}</span>
          </button>
          {updatedStr && <div className="updated"><span className="dot" /><span>{updatedStr}</span></div>}
        </header>

        <main id="mobile-main">
          <div className="tabs" role="group" aria-label={t.tabsAria}>
            {t.tabs.map((o) => (
              <button key={o.v} type="button" aria-pressed={tab === o.v}
                className={`tab${tab === o.v ? ' on' : ''}`} onClick={() => pickTab(o.v)}>{o.l}</button>
            ))}
          </div>

          {/* ══ Domestic tab ══════════════════════════════════════════════ */}
          {tab === 'domestic' && (data === null ? (
            <div className="splash" role="status"><div className="spin" aria-hidden="true" /><div style={{ fontWeight: 700 }}>{t.loading}</div></div>
          ) : (
            <>
              <section className="card wizard reveal">
                <h2>{t.wizTitle}</h2>
                <div className="q">{t.qBudget}</div>
                <div className="chips">
                  {t.budget.map((o) => (
                    <button key={o.v} type="button" className={`chip${o.v === budget ? ' on' : ''}`} aria-pressed={o.v === budget} onClick={() => setBudget(o.v)}>{o.l}</button>
                  ))}
                </div>
                <div className="q">{t.qGb}</div>
                <div className="chips">
                  {t.gb.map((o) => (
                    <button key={o.v} type="button" className={`chip${o.v === gbTier ? ' on' : ''}`} aria-pressed={o.v === gbTier} onClick={() => setGbTier(o.v)}>{o.l}</button>
                  ))}
                </div>
                <div className="q">{t.qGen}</div>
                <div className="chips">
                  {t.gen.map((o) => (
                    <button key={o.v} type="button" className={`chip${o.v === gen ? ' on' : ''}`} aria-pressed={o.v === gen} onClick={() => setGen(o.v)}>{o.l}</button>
                  ))}
                </div>
                <div className="q">{t.qMore}</div>
                <div className="carrier-row">
                  {t.facetChips.map((o) => (
                    <button key={o.v} type="button" className={`fchip${facetsOn.has(o.v) ? ' on' : ''}`}
                      aria-pressed={facetsOn.has(o.v)} onClick={() => toggleFacet(o.v)}>{o.l}</button>
                  ))}
                </div>
                {carriers.length > 1 && (
                  <>
                    <div className="q">{t.byCarrier}</div>
                    <div className="carrier-row">
                      {carriers.map((c) => {
                        const bc = getCarrierColor(c.id)
                        const on = selCarriers.has(c.id)
                        return (
                          <button key={c.id} type="button" className={`cpick${on ? ' on' : ''}`}
                            style={on ? { borderColor: bc, boxShadow: `inset 0 0 0 1px ${bc}`, background: `color-mix(in srgb, ${bc}, #fff 88%)` } : undefined}
                            aria-pressed={on} onClick={() => toggleCarrier(c.id)}>
                            {CARRIER_LOGOS[c.id] && <img src={CARRIER_LOGOS[c.id]} alt="" loading="lazy" />}
                            <bdi>{c.name}</bdi>
                          </button>
                        )
                      })}
                    </div>
                  </>
                )}
              </section>

              {picks.length > 0 && (
                <section className="reveal">
                  <h2 className="sec" style={{ marginBottom: 8 }}>{t.topPicks}</h2>
                  {picks.map(({ p, b }, i) => (
                    <div className={`pick${i === 0 ? ' first' : ''}`} key={p.id}>
                      <span className={`badge ${badgeCls[b]}`}>{t.badges[b]}</span>
                      <PlanCore p={p} />
                    </div>
                  ))}
                </section>
              )}

              <section className="reveal">
                <div className="list-head">
                  <h2 className="sec" style={{ marginBottom: 0 }}>{t.allPlans}</h2>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                    <span className="count-pill" aria-live="polite">{t.resultsN.replace('{n}', String(list.length))}</span>
                    <div className="sort-select">
                      <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label={t.sortLabel}>
                        {t.sorts.map((o) => <option key={o.v} value={o.v}>{o.l}</option>)}
                      </select>
                      <svg className="chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
                    </div>
                  </div>
                </div>
                {list.length ? list.map((p) => (
                  <div className="deal" key={p.id}><PlanCore p={p} /></div>
                )) : <div className="card empty">{t.empty}</div>}
              </section>

              <PriceAlertCard t={t} lang={lang} meta={{ sid, src: acq.src, campaign }} carriers={carriers} />
            </>
          ))}

          {/* ══ Roaming tab ═══════════════════════════════════════════════ */}
          {tab === 'roaming' && (
            <>
              <section className="card cross reveal">
                <div className="alert-tx">
                  <b>{t.esimCross}</b>
                  <span>{t.esimCrossSub}</span>
                </div>
                <button type="button" className="cross-btn"
                  onClick={() => window.open(esimHref, '_blank', 'noopener')}>
                  {t.esimCrossBtn}
                </button>
              </section>

              {abroad === null ? (
                <div className="splash" role="status"><div className="spin" aria-hidden="true" /><div style={{ fontWeight: 700 }}>{t.loading}</div></div>
              ) : (
                <section className="reveal">
                  <h2 className="sec">{t.roamTitle}</h2>
                  <p style={{ fontSize: 13, color: 'var(--sub)', fontWeight: 600, marginTop: -6, marginBottom: 12 }}>{t.roamSub}</p>
                  <div className="search-wrap">
                    <input className="search" type="text" value={roamQ} placeholder={t.roamSearch}
                      onChange={(e) => setRoamQ(e.target.value)} autoComplete="off" aria-label={t.roamSearch} />
                    <svg className="search-ic" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true">
                      <circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" />
                    </svg>
                  </div>
                  {roamCarriers.length > 1 && (
                    <div className="carrier-row" style={{ marginBottom: 12 }}>
                      <button type="button" className={`cpick${roamCarrier === 'all' ? ' on' : ''}`} aria-pressed={roamCarrier === 'all'} onClick={() => setRoamCarrier('all')}>{t.alertAll}</button>
                      {roamCarriers.map((id) => {
                        const bc = getCarrierColor(id)
                        const on = roamCarrier === id
                        return (
                          <button key={id} type="button" className={`cpick${on ? ' on' : ''}`} aria-pressed={on}
                            style={on ? { borderColor: bc, boxShadow: `inset 0 0 0 1px ${bc}`, background: `color-mix(in srgb, ${bc}, #fff 88%)` } : undefined}
                            onClick={() => setRoamCarrier(id)}>
                            {CARRIER_LOGOS[id] && <img src={CARRIER_LOGOS[id]} alt="" loading="lazy" />}
                            <bdi>{carrierLabel(id)}</bdi>
                          </button>
                        )
                      })}
                    </div>
                  )}
                  {roamView.hit && roamList.length > 0 && (
                    <p role="status" aria-live="polite" style={{ fontSize: 13, color: 'var(--sub)', fontWeight: 700, margin: '0 0 12px' }}>
                      {(roamList.length === roamView.total ? t.roamCountAll : t.roamCount)
                        .replace('{n}', String(roamList.length)).replace('{total}', String(roamView.total))}
                    </p>
                  )}
                  {roamList.length ? roamList.map((p, i) => {
                    const cc = getCountriesForAbroadPlan(p)
                    const hitC = roamView.hit?.get(p)
                    const apps = getAppsForPlan(p)
                    return (
                      <div className="deal" key={`${p.carrier}|${p.plan_name}|${i}`}>
                        <div className="deal-row">
                          <CarrierLogo carrier={p.carrier} />
                          <div className="deal-info">
                            <div className="deal-provider"><bdi>{carrierLabel(p.carrier)}</bdi></div>
                            <div className="deal-name"><bdi>{p.plan_name}</bdi></div>
                            <div className="deal-meta">
                              {p.data_gb != null && <bdi>{p.data_gb < 1 ? `${Math.round(p.data_gb * 1024)}MB` : `${+p.data_gb}GB`}</bdi>}
                              {/* NULL data_gb on abroad rows = voice-minutes package (no data), not unlimited */}
                              {p.data_gb == null && !p.minutes && <bdi>{t.unlimited}</bdi>}
                              {p.days != null && <>{(p.data_gb != null || !p.minutes) && <span className="deal-sep" aria-hidden="true">·</span>}<bdi>{p.days} {p.days === 1 ? t.dayU : t.daysU}</bdi></>}
                              {p.minutes != null && p.minutes !== '' && <><span className="deal-sep" aria-hidden="true">·</span><bdi>{p.minutes} {t.minutesU}</bdi></>}
                            </div>
                          </div>
                          <div className="deal-price">
                            <div className="price-main" dir="ltr">₪{fmtNum(p.price)}</div>
                          </div>
                        </div>
                        {(cc?.countries?.length || apps) && (
                          <div className="tags">
                            {hitC && <span className="tag ok">{t.roamIncl.replace('{c}', lang === 'he' ? hitC : destKey(hitC))}</span>}
                            {cc?.countries?.length > 0 && <span className="tag">{t.countriesN.replace('{n}', String(cc.countries.length))}</span>}
                            {apps?.apps?.length > 0 && <span className="tag">{t.appsN.replace('{n}', String(apps.apps.length))}</span>}
                          </div>
                        )}
                        <div className="deal-bottom">
                          <button type="button" className="get" onClick={() => openCarrier(p, 'roaming')} aria-label={`${t.goto.replace('{carrier}', carrierLabel(p.carrier))} (${t.external})`}>
                            {t.goto.replace('{carrier}', carrierLabel(p.carrier))}
                          </button>
                          {(p.info || p.terms_url || (p.extras || []).length > 0) && (
                            <button type="button" className="ghost" onClick={() => setDetail(p)} aria-label={`${t.details} - ${p.plan_name}`}>{t.details}</button>
                          )}
                          <button type="button" className="bell-btn" title={t.remBell} aria-label={`${t.remBell} - ${p.plan_name}`}
                            onClick={() => setRemindFor({ plan: p, type: 'roaming' })}><BellIcon /></button>
                        </div>
                      </div>
                    )
                  }) : <div className="card empty">{t.empty}</div>}
                </section>
              )}
            </>
          )}

          {/* ══ Bill check tab (lazy; kept mounted once opened) ══════════ */}
          {billOpened && (
            <div hidden={tab !== 'bill'}>
              <Suspense fallback={<div className="splash" role="status" style={{ minHeight: 160 }}><div className="spin" aria-hidden="true" /></div>}>
                <BillCheck lang={lang} Logo={CarrierLogo} sid={sid} src={acq.src} campaign={campaign}
                  onCarrier={(p) => openCarrier(p, 'bill')} onTab={pickTab} />
              </Suspense>
            </div>
          )}

          {/* ══ Coverage tab ══════════════════════════════════════════════ */}
          {tab === 'coverage' && (
            <CoverageTab t={t} initialAddr={_initParam('addr') || ''}
              onCarrier={(p) => openCarrier(p, 'coverage')}
              track={() => api.trackMobile({ type: 'coverage_check', sid, tab: 'coverage', src: acq.src, campaign, lang })}
              onAddr={(q) => {
                const next = new URLSearchParams(params)
                if (q) next.set('addr', q); else next.delete('addr')
                setParams(next, { replace: true })
              }} />
          )}

          {/* ══ Content-services tab ══════════════════════════════════════ */}
          {tab === 'content' && (content === null ? (
            <div className="splash" role="status"><div className="spin" aria-hidden="true" /><div style={{ fontWeight: 700 }}>{t.loading}</div></div>
          ) : (
            <section className="reveal">
              <h2 className="sec">{t.contentTitle}</h2>
              <p style={{ fontSize: 13, color: 'var(--sub)', fontWeight: 600, marginTop: -6, marginBottom: 12 }}>{t.contentSub}</p>
              {contentByService.length ? contentByService.map(([service, rows]) => (
                <div className="card" key={service} style={{ marginBottom: 10 }}>
                  <h3 style={{ fontSize: 14.5, fontWeight: 800, marginBottom: 6 }}><bdi>{service}</bdi></h3>
                  {rows.map((p, i) => (
                    <div className="svc-row" key={`${p.carrier}|${i}`}>
                      <CarrierLogo carrier={p.carrier} size={36} />
                      <div className="svc-meta">
                        <div className="svc-carrier">
                          <bdi>{carrierLabel(p.carrier)}</bdi>
                          {p.free_trial && <span className="trial">{t.freeTrial}: {p.free_trial}</span>}
                        </div>
                        {p.note && <div className="svc-note"><bdi>{p.note}</bdi></div>}
                      </div>
                      <div className="svc-price"><bdi>{p.price}</bdi></div>
                      <button type="button" className="bell-btn sm" title={t.remBell} aria-label={`${t.remBell} - ${p.service}`}
                        onClick={() => setRemindFor({ plan: { carrier: p.carrier, plan_name: p.service }, type: 'content' })}>
                        <BellIcon /></button>
                    </div>
                  ))}
                </div>
              )) : <div className="card empty">{t.empty}</div>}
            </section>
          ))}

          <div className="trust">{miniMarkup(t.trust)}</div>
        </main>

        <footer>
          <div className="freepill">{t.poweredFree}</div>
          <div className="powered">Powered by <b>MOCA</b> ⚡ Market Intelligence</div>
          {/* Crawlable cross-link into the eSIM consumer cluster (internal-link SEO) */}
          <div style={{ margin: '10px 0', fontSize: 13 }}>
            <a href={esimHref}>{t.esimCross}</a>
          </div>
          <div className="disclaim">{t.disclaim}</div>
          <div style={{ marginTop: 10, fontSize: 12 }}>
            <a href={`/privacy${lang === 'en' ? '?lang=en' : ''}`}>{t.privacyL}</a>
            {' · '}
            <a href={`/terms${lang === 'en' ? '?lang=en' : ''}`}>{t.termsL}</a>
            {' · '}
            <a href={`/cookies${lang === 'en' ? '?lang=en' : ''}`}>{t.cookiesL}</a>
            {' · '}
            <a href={`/accessibility${lang === 'en' ? '?lang=en' : ''}`}>{t.accessL}</a>
          </div>
        </footer>
      </div>
      <CookieBanner lang={lang} />

      {detail && <DetailsModal plan={detail} t={t} onClose={() => setDetail(null)} />}
      {remindFor && (
        <ReminderModal plan={remindFor.plan} planType={remindFor.type} t={t} lang={lang}
          meta={{ sid, src: acq.src, campaign }}
          onClose={() => setRemindFor(null)} />
      )}
    </div>
  )
}
