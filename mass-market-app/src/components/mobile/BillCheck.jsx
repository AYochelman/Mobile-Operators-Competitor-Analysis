import { useEffect, useRef, useState } from 'react'
import { api } from '../../lib/api'
import { carrierLabel } from '../../data/carrierLabels'

/* ════════════════════════════════════════════════════════════════════════
   "ניתוח חשבון" tab of /mobile-deals (lazy chunk, rendered inside #mobile-app).
   A photo or PDF of a monthly bill -> POST /api/mobile/bill/scan (Claude reads
   the plan facts; the file is never stored) -> an editable reading ->
   POST /api/mobile/bill/recommend (pure Python, no AI) -> what is POSSIBLE
   (every cheaper plan that covers the usage) and what we RECOMMEND (same host
   network when its price is close, else the cheapest, else a plan change at
   the current carrier, else stay). Manual entry skips the upload entirely.
   Logic lives in bill_scan.py; this file only collects input and renders.
   ════════════════════════════════════════════════════════════════════════ */

const CARRIERS = ['partner', 'pelephone', 'hotmobile', 'cellcom', 'mobile019', 'xphone', 'wecom', 'neptucom', 'golan', 'rami_levy']
const MAX_LINES = 8
const MAX_IMAGES = 4
const MAX_PDF_BYTES = 10 * 1024 * 1024
const IMG_MAX_SIDE = 2000

const COPY = {
  he: {
    title: 'ניתוח חשבון סלולרי',
    sub: 'העלו צילום או PDF של החשבון החודשי. נקרא ממנו את המחיר, הנפח והשימוש, ונשווה מול החבילות של כל 10 המפעילים לשנה הקרובה.',
    photo: 'צילום החשבון',
    file: 'בחירת תמונה או PDF',
    tip: 'הכי חשוב: עמוד הפירוט של כל קו (מחיר, נפח גלישה ושימוש). אפשר עד 4 צילומים או קובץ PDF אחד.',
    remove: 'הסרה',
    preparing: 'מכינים את הקבצים…',
    consent: 'אישור: שליחת החשבון לקריאה אוטומטית, לפי מדיניות הפרטיות',
    privacy: 'הקובץ נשלח לקריאה אוטומטית (Claude של Anthropic) ולא נשמר אצלנו. נקראים ממנו רק פרטי התוכנית: מחירים, נפח, שימוש ותוספות. שם, טלפון, ת"ז ומספר חשבון לא נקראים ולא נשמרים, ואפשר להסתיר אותם בצילום בלי שזה ישנה את התוצאה. פרטי התוכנית נשמרים לסטטיסטיקה אנונימית בלבד, בלי שום פרט מזהה.',
    privacyL: 'מדיניות הפרטיות',
    analyze: 'ניתוח החשבון',
    or: 'או',
    manual: 'הזנה ידנית, בלי העלאה',
    reading: ['קוראים את החשבון…', 'מזהים את התוכנית, המחיר והשימוש…', 'משווים מול החבילות של 10 המפעילים…', 'עוד כמה שניות…'],
    readingSub: 'זה לוקח בדרך כלל חצי דקה עד דקה.',
    readTitle: 'מה קראנו בחשבון',
    period: 'חשבון {p}',
    total: 'סה"כ לתשלום: ₪{n}',
    lowConf: 'חלק מהפרטים לא נקראו בוודאות. כדאי לעבור עליהם ולתקן אם צריך.',
    edit: 'תיקון הפרטים',
    closeEdit: 'סגירת העריכה',
    manualTitle: 'פרטי החשבון',
    manualSub: 'הפרטים מופיעים בעמוד הפירוט של החשבון. מספיק מחיר ונפח, ושימוש בפועל אם ידוע. הפרטים נשמרים לסטטיסטיקה אנונימית בלבד.',
    carrier: 'המפעיל הנוכחי',
    carrierUnknown: 'אחר / לא ידוע',
    line: 'קו {n}',
    planName: 'שם החבילה (לא חובה)',
    price: 'מחיר לחודש (₪)',
    allowance: 'נפח גלישה בחבילה (GB)',
    unlimited: 'ללא הגבלה',
    used: 'גלישה בפועל בחודש (GB)',
    usedHint: 'מופיע בחשבון או בהגדרות הטלפון (נתונים סלולריים)',
    lineType: 'סוג קו',
    types: { phone: 'סמארטפון', data_only: 'גלישה בלבד (טאבלט, מודם)', kosher: 'קו כשר' },
    fiveG: 'החבילה כוללת 5G',
    more: 'פרטים נוספים: הנחה, דקות, מכשיר',
    listPrice: 'המחיר אחרי ההנחה (₪)',
    discountEnd: 'ההנחה מסתיימת ב-',
    minutes: 'דקות שיחה בחודש',
    device: 'תשלום על מכשיר בחודש (₪)',
    deviceLeft: 'תשלומים שנותרו',
    addLine: '+ הוספת קו',
    removeLine: 'הסרת הקו',
    compute: 'חישוב ההמלצה',
    recompute: 'חישוב מחדש',
    computing: 'מחשבים…',
    again: 'ניתוח חשבון אחר',
    lineSum: '₪{p} לחודש',
    gbUnl: 'ללא הגבלה',
    gbUnknown: 'נפח לא ידוע',
    usedSum: 'נוצלו {n}GB',
    priceMissing: 'מחיר לא ידוע',
    res: {
      saveSwitch: 'אפשר לחסוך כ-₪{n} בשנה',
      saveChange: 'אפשר לחסוך כ-₪{n} בשנה, בלי לעבור מפעיל',
      stay: 'החבילה הנוכחית משתלמת',
      staySub: 'לא נמצאה חבילה שמכסה את אותו שימוש בפחות כסף, בפער שמצדיק מעבר (לפחות ₪{n} בשנה).',
      today: 'היום, על החבילות בלבד: כ-₪{y} בשנה (₪{m} בחודש בממוצע).',
      withRec: 'עם ההמלצה: כ-₪{y} בשנה.',
      single: 'כל {n} הקווים אצל {carrier}: כ-₪{y} בשנה, חיסכון של כ-₪{s}.',
      noPrice: 'חסר מחיר חודשי, ולכן אין השוואה. אפשר להוסיף אותו בתיקון הפרטים.',
      partial: 'חסר מחיר חודשי ל-{n} מתוך {t} הקווים, ולכן אין סיכום או חיסכון לכל החשבון. ההשוואה לכל קו שיש לו מחיר מופיעה למטה, ואפשר להוסיף את המחיר החסר בתיקון הפרטים.',
      current: 'היום: ₪{m} לחודש · כ-₪{y} בשנה',
      need: 'נדרש: כ-{n}GB',
      basis: {
        usage: 'לפי השימוש בחשבון, עם מרווח',
        allowance: 'לפי נפח החבילה הנוכחית (השימוש לא הופיע בחשבון)',
        unlimited_guess: 'החבילה ללא הגבלה והשימוש לא הופיע בחשבון, לכן חישבנו לפי {n}GB',
        default: 'הנפח והשימוש לא הופיעו בחשבון, לכן חישבנו לפי {n}GB',
        kosher: 'קו כשר: ההשוואה רק למסלולים כשרים',
      },
      rec: 'מומלץ',
      alts: 'אפשר גם',
      perMonth: 'לחודש',
      promo: '₪{p} ל-{m} חודשים, אחר כך ₪{price}',
      firstYear: 'שנה ראשונה: ₪{n}',
      saving: 'חיסכון של כ-₪{n} בשנה',
      savingShort: '₪{n} פחות בשנה',
      reason: {
        same_network: 'פועלת על אותה רשת שבה הקו פועל היום ({net}), כך שהקליטה צפויה להישאר אותו דבר.',
        cheapest: 'החבילה הזולה ביותר שמכסה את השימוש. היא פועלת על רשת אחרת ({net}), לכן כדאי לבדוק כיסוי בבית ובעבודה לפני מעבר.',
        cheapest_unknown: 'החבילה הזולה ביותר שמכסה את השימוש. כדאי לבדוק כיסוי בבית ובעבודה לפני מעבר.',
        same_carrier: 'בלי לעבור מפעיל: חבילה זולה יותר אצל {carrier}. אפשר לבקש מעבר מסלול בשירות הלקוחות.',
      },
      ownPlan: 'בלי לעבור מפעיל: {plan} ב-₪{p} לחודש (חיסכון של כ-₪{s} בשנה).',
      verdict: {
        stay: 'החבילה הנוכחית משתלמת: לא נמצאה חלופה זולה מספיק כדי להצדיק מעבר.',
        no_match: 'לא נמצאה חבילה שמכסה את השימוש של הקו הזה.',
        missing_price: 'חסר מחיר חודשי לקו הזה, ולכן אין השוואה.',
      },
      goto: 'לאתר {carrier}',
      coverage: 'בדיקת כיסוי',
      tags: { same: 'אותה רשת', net: 'רשת {net}', unl: 'ללא הגבלה', lines: 'בהצטרפות {n} קווים', roam: 'כולל גלישה בחו"ל' },
      insTitle: 'שווה לדעת',
      linePrefix: 'קו {n}: ',
      ins: {
        discount_ends: 'ההנחה מסתיימת ב-{end}: המחיר יעלה מ-₪{p} ל-₪{lp}. החישוב כבר כולל את העלייה.',
        discount_unknown_end: 'יש הנחה (₪{p} במקום ₪{lp}) בלי תאריך סיום בחשבון. חישבנו לפי המחיר הנוכחי לכל השנה; אם ההנחה מסתיימת קודם, החיסכון במעבר גדול יותר. אפשר להוסיף את תאריך הסיום בתיקון הפרטים.',
        device: 'יש תשלומים על מכשיר: ₪{m} לחודש{left}. מעבר מפעיל לא מבטל אותם, והיתרה עשויה להיגבות בבת אחת. כדאי לבדוק מול המפעיל לפני מעבר.',
        deviceLeft: ', עוד {n} תשלומים',
        oversized: 'נוצלו {used}GB מתוך {allow}GB, כך שאין צורך בחבילה גדולה. ההשוואה נעשית לפי השימוש בפועל, לא לפי נפח החבילה.',
        usage_unknown: 'השימוש בגלישה לא הופיע בחשבון. הנתון נמצא בהגדרות הטלפון (נתונים סלולריים), והזנה שלו תדייק את ההמלצה.',
        roaming: 'בחשבון יש חיובי חו"ל של ₪{n}. חבילה לחו"ל שנקנית מראש בדרך כלל זולה יותר.',
        roamingBtn: 'לחבילות לחו"ל',
        addons: 'שירותים נוספים בחשבון: {names}{m}. אם אין בהם צורך, אפשר לבטל אותם גם בלי לעבור מפעיל.',
        addonsM: ' (₪{n} לחודש)',
      },
      note: 'החישוב לפי העלות בשנה הקרובה: מחיר מבצע נספר רק לחודשים שלו, והנחה שבחשבון נספרת עד מועד הסיום שלה. כל הסכומים כוללים מע"מ. המחירים נאספים מאתרי המפעילים פעמיים ביום, ולפני מעבר כדאי לוודא את התנאים באתר המפעיל. במעבר מפעיל המספר נשאר (ניוד מספר).',
      updated: 'מחירי המפעילים עודכנו ב-{d}.',
    },
    err: {
      consent: 'צריך לאשר את שליחת החשבון לקריאה.',
      disabled: 'ניתוח חשבון לא זמין כרגע. אפשר להזין את הפרטים ידנית.',
      no_files: 'לא נבחר קובץ.',
      too_many: 'אפשר עד 4 צילומים או קובץ PDF אחד.',
      bad_type: 'סוג הקובץ לא נתמך. אפשר צילום (JPG, PNG) או PDF.',
      too_large: 'הקובץ גדול מדי (עד 10MB).',
      too_many_pages: 'קובץ ה-PDF ארוך מדי (עד 15 עמודים). אפשר להעלות רק את עמודי הפירוט.',
      busy: 'היום כבר בוצעו הרבה בדיקות. אפשר לנסות שוב מחר, או להזין את הפרטים ידנית עכשיו.',
      rate: 'יותר מדי בדיקות בזמן קצר. אפשר לנסות שוב מאוחר יותר, או להזין את הפרטים ידנית.',
      failed: 'הקריאה נכשלה. אפשר לנסות שוב בעוד רגע.',
      declined: 'לא הצלחנו לקרוא את החשבון. כדאי לנסות צילום חד יותר, או להזין את הפרטים ידנית.',
      unreadable: 'לא הצלחנו לקרוא את החשבון. כדאי לנסות צילום חד יותר, או להזין את הפרטים ידנית.',
      not_bill: 'הקובץ לא נראה כמו חשבון סלולרי.',
      decode: 'לא הצלחנו לפתוח את התמונה. אפשר לנסות צילום מסך או PDF.',
      no_price: 'צריך להזין מחיר חודשי לפחות לקו אחד.',
      no_lines: 'צריך להזין מחיר חודשי לפחות לקו אחד.',
      generic: 'משהו השתבש. אפשר לנסות שוב.',
    },
  },
  en: {
    title: 'Mobile bill check',
    sub: 'Upload a photo or PDF of the monthly bill. We read the price, data allowance and usage from it and compare them with the plans of all 10 carriers over the coming year.',
    photo: 'Photograph the bill',
    file: 'Choose an image or PDF',
    tip: 'What matters most is the per-line detail page (price, data allowance and usage). Up to 4 photos or one PDF.',
    remove: 'Remove',
    preparing: 'Preparing the files…',
    consent: 'I agree to the bill being read automatically, under the privacy policy',
    privacy: 'The file is sent for automatic reading (Claude by Anthropic) and is not stored by us. Only plan details are read: prices, allowance, usage and add-ons. Names, phone numbers, ID and account numbers are neither read nor kept, and covering them in the photo does not change the result. The plan details are kept for anonymous statistics only, with nothing that links them to you.',
    privacyL: 'Privacy policy',
    analyze: 'Check the bill',
    or: 'or',
    manual: 'Type the details instead',
    reading: ['Reading the bill…', 'Finding the plan, price and usage…', 'Comparing with the plans of 10 carriers…', 'A few more seconds…'],
    readingSub: 'This usually takes 30 to 60 seconds.',
    readTitle: 'What we read on the bill',
    period: 'Bill for {p}',
    total: 'Total due: ₪{n}',
    lowConf: 'Some details could not be read with confidence. Worth going over them.',
    edit: 'Correct the details',
    closeEdit: 'Close editing',
    manualTitle: 'Bill details',
    manualSub: 'The details are on the bill\'s per-line page. Price and allowance are enough; actual usage helps if known. The details are kept for anonymous statistics only.',
    carrier: 'Current carrier',
    carrierUnknown: 'Other / unknown',
    line: 'Line {n}',
    planName: 'Plan name (optional)',
    price: 'Monthly price (₪)',
    allowance: 'Data in the plan (GB)',
    unlimited: 'Unlimited',
    used: 'Data actually used per month (GB)',
    usedHint: 'On the bill, or in the phone settings (mobile data)',
    lineType: 'Line type',
    types: { phone: 'Smartphone', data_only: 'Data only (tablet, modem)', kosher: 'Kosher line' },
    fiveG: 'The plan includes 5G',
    more: 'More details: discount, minutes, device',
    listPrice: 'Price after the discount (₪)',
    discountEnd: 'Discount ends in',
    minutes: 'Call minutes per month',
    device: 'Device installment per month (₪)',
    deviceLeft: 'Installments left',
    addLine: '+ Add a line',
    removeLine: 'Remove line',
    compute: 'Get the recommendation',
    recompute: 'Recalculate',
    computing: 'Calculating…',
    again: 'Check another bill',
    lineSum: '₪{p} / month',
    gbUnl: 'Unlimited',
    gbUnknown: 'Allowance unknown',
    usedSum: '{n}GB used',
    priceMissing: 'Price unknown',
    res: {
      saveSwitch: 'You could save about ₪{n} a year',
      saveChange: 'You could save about ₪{n} a year without switching carrier',
      stay: 'The current plan is good value',
      staySub: 'No plan covers the same usage for enough less to justify a switch (at least ₪{n} a year).',
      today: 'Today, plans only: about ₪{y} a year (₪{m} a month on average).',
      withRec: 'With the recommendation: about ₪{y} a year.',
      single: 'All {n} lines with {carrier}: about ₪{y} a year, saving about ₪{s}.',
      noPrice: 'No monthly price, so no comparison. It can be added under Correct the details.',
      partial: '{n} of the {t} lines have no monthly price, so there is no total or saving for the whole bill. Each priced line is compared below, and the missing price can be added under Correct the details.',
      current: 'Today: ₪{m} / month · about ₪{y} a year',
      need: 'Needed: about {n}GB',
      basis: {
        usage: 'from the usage on the bill, with headroom',
        allowance: 'from the current plan\'s allowance (usage was not on the bill)',
        unlimited_guess: 'the plan is unlimited and usage was not on the bill, so we assumed {n}GB',
        default: 'neither allowance nor usage was on the bill, so we assumed {n}GB',
        kosher: 'kosher line: compared with kosher plans only',
      },
      rec: 'Recommended',
      alts: 'Also possible',
      perMonth: '/ month',
      promo: '₪{p} for {m} months, then ₪{price}',
      firstYear: 'First year: ₪{n}',
      saving: 'Saves about ₪{n} a year',
      savingShort: '₪{n} less a year',
      reason: {
        same_network: 'Runs on the same network the line uses today ({net}), so reception should stay the same.',
        cheapest: 'The cheapest plan that covers the usage. It runs on a different network ({net}), so check coverage at home and at work before switching.',
        cheapest_unknown: 'The cheapest plan that covers the usage. Check coverage at home and at work before switching.',
        same_carrier: 'No switch needed: a cheaper plan at {carrier}. Ask customer service to change the plan.',
      },
      ownPlan: 'Without switching: {plan} at ₪{p} a month (saves about ₪{s} a year).',
      verdict: {
        stay: 'The current plan is good value: no alternative is cheap enough to justify a switch.',
        no_match: 'No plan covers this line\'s usage.',
        missing_price: 'This line has no monthly price, so there is no comparison.',
      },
      goto: 'Go to {carrier}',
      coverage: 'Check coverage',
      tags: { same: 'Same network', net: '{net} network', unl: 'Unlimited', lines: 'With {n} lines', roam: 'Includes data abroad' },
      insTitle: 'Worth knowing',
      linePrefix: 'Line {n}: ',
      ins: {
        discount_ends: 'The discount ends in {end}: the price goes up from ₪{p} to ₪{lp}. The calculation already includes the rise.',
        discount_unknown_end: 'There is a discount (₪{p} instead of ₪{lp}) with no end date on the bill. We used the current price for the whole year; if the discount ends sooner, switching saves more. The end date can be added under Correct the details.',
        device: 'There are device installments: ₪{m} a month{left}. Switching carrier does not cancel them, and the balance may be charged at once. Check with the carrier before switching.',
        deviceLeft: ', {n} installments left',
        oversized: '{used}GB used out of {allow}GB, so a big plan is not needed. The comparison uses actual usage, not the plan allowance.',
        usage_unknown: 'Data usage was not on the bill. It is in the phone settings (mobile data), and adding it makes the recommendation more accurate.',
        roaming: 'The bill has ₪{n} of roaming charges. A travel package bought in advance is usually cheaper.',
        roamingBtn: 'Travel packages',
        addons: 'Add-ons on the bill: {names}{m}. If they are not needed, they can be cancelled without switching carrier.',
        addonsM: ' (₪{n} a month)',
      },
      note: 'Costs are for the coming year: a promo price counts only for its months, and a discount on the bill counts until it ends. All amounts include VAT. Carrier prices are collected from their sites twice a day; confirm the terms on the carrier\'s site before switching. The number stays the same when switching (number porting).',
      updated: 'Carrier prices updated {d}.',
    },
    err: {
      consent: 'Please agree to the bill being read.',
      disabled: 'Bill check is unavailable right now. The details can be typed in instead.',
      no_files: 'No file chosen.',
      too_many: 'Up to 4 photos or one PDF.',
      bad_type: 'File type not supported. Use a photo (JPG, PNG) or a PDF.',
      too_large: 'The file is too large (up to 10MB).',
      too_many_pages: 'The PDF is too long (up to 15 pages). Upload just the detail pages.',
      busy: 'Many checks have run today. Try again tomorrow, or type the details in now.',
      rate: 'Too many checks in a short time. Try again later, or type the details in.',
      failed: 'Reading failed. Try again in a moment.',
      declined: 'We could not read the bill. Try a sharper photo, or type the details in.',
      unreadable: 'We could not read the bill. Try a sharper photo, or type the details in.',
      not_bill: 'The file does not look like a mobile bill.',
      decode: 'Could not open the image. Try a screenshot or a PDF.',
      no_price: 'Enter a monthly price for at least one line.',
      no_lines: 'Enter a monthly price for at least one line.',
      generic: 'Something went wrong. Please try again.',
    },
  },
}

const CSS = `
#mobile-app .bill-pick{display:flex;gap:8px;flex-wrap:wrap}
#mobile-app .bill-pick>label{position:relative;flex:1 1 150px;text-align:center;cursor:pointer}
#mobile-app .bill-pick input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
#mobile-app .bill-pick label:focus-within{outline:3px solid var(--c1);outline-offset:2px}
#mobile-app .bill-files{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
#mobile-app .bill-file{display:flex;align-items:center;gap:8px;border:1.5px solid var(--line);border-radius:12px;padding:6px 8px;background:var(--bg);font-size:12px;font-weight:700;max-width:100%;min-width:0}
#mobile-app .bill-file img{width:40px;height:40px;object-fit:cover;border-radius:8px;flex:none}
#mobile-app .bill-file .pdf{width:40px;height:40px;border-radius:8px;background:var(--cream);display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;color:var(--c1);flex:none}
#mobile-app .bill-file span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:140px}
#mobile-app .bill-file button{border:0;background:var(--cream);color:var(--sub);border-radius:999px;cursor:pointer;font:inherit;font-size:11.5px;font-weight:800;padding:4px 9px;flex:none}
#mobile-app .bill-tip{font-size:12px;color:var(--sub);font-weight:600;line-height:1.55;margin-top:10px}
#mobile-app .bill-or{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:12px;font-weight:700;margin:14px 0 10px}
#mobile-app .bill-or::before,#mobile-app .bill-or::after{content:"";flex:1;height:1px;background:var(--line)}
#mobile-app .bill-wide{width:100%}
#mobile-app .bill-line{border:1.5px solid var(--line);border-radius:16px;padding:12px 14px;margin-top:12px}
#mobile-app .bill-line-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
#mobile-app .bill-line-head b{font-size:14px;font-weight:800}
#mobile-app .bill-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
#mobile-app .bill-grid .full{grid-column:1/-1}
#mobile-app .bill-field label{display:block;font-size:12px;font-weight:800;color:var(--sub);margin-bottom:4px}
#mobile-app .bill-field .rem-check{margin-top:6px}
#mobile-app .bill-link{background:none;border:0;padding:0;font:inherit;font-size:12.5px;font-weight:800;color:#8f3f16;cursor:pointer;text-decoration:underline;text-underline-offset:2px}
#mobile-app .bill-sum-line{font-size:13px;font-weight:600;color:var(--ink);padding:7px 0;border-bottom:1px solid var(--cream);line-height:1.5}
#mobile-app .bill-sum-line:last-child{border-bottom:0}
#mobile-app .bill-head{font-size:21px;font-weight:800;line-height:1.3}
#mobile-app .bill-head.good{color:var(--down-text)}
#mobile-app .bill-p{font-size:13.5px;color:var(--sub);font-weight:600;line-height:1.55;margin-top:6px}
#mobile-app .bill-lcard{margin-top:12px}
#mobile-app .bill-ltitle{font-size:15px;font-weight:800;overflow-wrap:anywhere}
#mobile-app .bill-opt{border:1.5px solid var(--line);border-radius:16px;padding:12px 14px;margin-top:12px}
#mobile-app .bill-opt.rec{border-color:color-mix(in srgb,var(--c2),#fff 30%);background:color-mix(in srgb,var(--c2),#fff 95%)}
#mobile-app .bill-badge{display:inline-block;font-size:11px;font-weight:800;background:var(--c1);color:#fff;border-radius:999px;padding:3px 11px;margin-bottom:9px}
#mobile-app .bill-save{font-size:14px;font-weight:800;color:var(--down-text);margin-top:8px}
#mobile-app .bill-acts{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
#mobile-app .bill-acts .get{flex:1 1 140px}
#mobile-app .bill-acts .ghost{flex:1 1 120px}
#mobile-app .bill-sub-h{font-size:13px;font-weight:800;color:var(--sub);margin:14px 0 2px}
#mobile-app .bill-alt{display:flex;align-items:center;gap:10px;width:100%;border:0;border-bottom:1px solid var(--cream);background:none;padding:10px 0;font:inherit;color:inherit;text-align:start;cursor:pointer}
#mobile-app .bill-alt:last-child{border-bottom:0}
#mobile-app .bill-alt .pchip{width:34px;height:34px;border-radius:10px}
#mobile-app .bill-alt-mid{flex:1;min-width:0}
#mobile-app .bill-alt-name{font-size:13.5px;font-weight:800}
#mobile-app .bill-alt-plan{font-size:12px;color:var(--sub);font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#mobile-app .bill-alt-end{text-align:end;flex:none}
#mobile-app .bill-alt-price{font-size:14px;font-weight:800;white-space:nowrap}
#mobile-app .bill-alt-save{font-size:11.5px;font-weight:700;color:var(--down-text);white-space:nowrap}
#mobile-app .bill-ins{list-style:none;display:flex;flex-direction:column;gap:10px}
#mobile-app .bill-ins li{font-size:13px;line-height:1.6;color:var(--ink);font-weight:600;padding-inline-start:14px;position:relative}
#mobile-app .bill-ins li::before{content:"";position:absolute;inset-inline-start:0;top:.62em;width:6px;height:6px;border-radius:50%;background:var(--c2)}
#mobile-app .bill-warn{background:#f8ead9;color:#8a4a17;border-radius:12px;padding:9px 12px;font-size:12.5px;font-weight:700;margin-top:10px;line-height:1.5}
@media (max-width:340px){#mobile-app .bill-grid{grid-template-columns:1fr}}
`

// ── helpers ───────────────────────────────────────────────────────────────

const fill = (s, vars) => Object.entries(vars).reduce((acc, [k, v]) => acc.split(`{${k}}`).join(String(v)), s)

const money = (n) => {
  if (n == null || Number.isNaN(+n)) return ''
  const r = Math.round(+n * 100) / 100
  return Number.isInteger(r) ? r.toLocaleString('en-US') : r.toFixed(2).replace(/0$/, '')
}
const money0 = (n) => (n == null ? '' : Math.round(+n).toLocaleString('en-US'))
const gbStr = (n) => (n == null ? '' : (Math.round(+n * 10) / 10).toLocaleString('en-US'))

// 'YYYY-MM' -> 'MM/YYYY'
const monthStr = (ym) => {
  const m = /^(\d{4})-(\d{2})/.exec(ym || '')
  return m ? `${m[2]}/${m[1]}` : ''
}
const dayStr = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '')
  return m ? `${m[3]}.${m[2]}.${m[1]}` : ''
}

const emptyLine = () => ({
  plan_name: '', monthly_price: '', list_price: '', discount_end: '',
  data_allowance_gb: '', data_unlimited: false, data_used_gb: '', minutes_used: '',
  line_type: 'phone', is_5g: false, device_installment: '', device_installments_left: '',
  roaming_charges: null, addons: [], more: false,
})

const str = (v) => (v == null ? '' : String(v))
const numOrNull = (v) => {
  if (v === '' || v == null) return null
  const n = Number(String(v).replace(',', '.'))
  return Number.isFinite(n) && n >= 0 ? n : null
}

// Server bill -> form state (strings for the inputs).
function toForm(bill) {
  const lines = (bill.lines || []).map((ln) => ({
    plan_name: ln.plan_name || '',
    monthly_price: str(ln.monthly_price),
    list_price: str(ln.list_price),
    discount_end: ln.discount_end || '',
    data_allowance_gb: str(ln.data_allowance_gb),
    data_unlimited: Boolean(ln.data_unlimited),
    data_used_gb: str(ln.data_used_gb),
    minutes_used: str(ln.minutes_used),
    line_type: ln.line_type || 'phone',
    is_5g: Boolean(ln.is_5g),
    device_installment: str(ln.device_installment),
    device_installments_left: str(ln.device_installments_left),
    roaming_charges: ln.roaming_charges ?? null,
    addons: ln.addons || [],
    more: Boolean(ln.list_price != null || ln.device_installment != null),
  }))
  return { carrier: bill.carrier || '', lines: lines.length ? lines : [emptyLine()] }
}

// Form state -> bill for /api/mobile/bill/recommend (server re-normalizes).
function fromForm(form) {
  return {
    carrier: form.carrier || null,
    lines: form.lines.map((ln) => ({
      plan_name: ln.plan_name.trim(),
      monthly_price: numOrNull(ln.monthly_price),
      list_price: numOrNull(ln.list_price),
      discount_end: ln.discount_end || null,
      data_allowance_gb: ln.data_unlimited ? null : numOrNull(ln.data_allowance_gb),
      data_unlimited: ln.data_unlimited,
      data_used_gb: numOrNull(ln.data_used_gb),
      minutes_used: numOrNull(ln.minutes_used),
      line_type: ln.line_type,
      is_5g: ln.is_5g,
      device_installment: numOrNull(ln.device_installment),
      device_installments_left: numOrNull(ln.device_installments_left),
      roaming_charges: ln.roaming_charges,
      addons: ln.addons,
    })),
  }
}

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => { URL.revokeObjectURL(url); resolve(img) }
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('decode')) }
    img.src = url
  })
}

// Any browser-decodable image -> JPEG, long side <= IMG_MAX_SIDE (keeps small
// print legible while staying well under the server's per-image limit).
async function imageToJpeg(file) {
  const img = await loadImage(file)
  const w0 = img.naturalWidth, h0 = img.naturalHeight
  if (!w0 || !h0) throw new Error('decode')
  const scale = Math.min(1, IMG_MAX_SIDE / Math.max(w0, h0))
  const w = Math.round(w0 * scale), h = Math.round(h0 * scale)
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, w, h)
  ctx.drawImage(img, 0, 0, w, h)
  const url = canvas.toDataURL('image/jpeg', 0.85)
  return { type: 'image/jpeg', data: url.split(',')[1], preview: url }
}

function readBase64(file) {
  return new Promise((resolve, reject) => {
    const r = new FileReader()
    r.onload = () => resolve(String(r.result).split(',')[1] || '')
    r.onerror = () => reject(new Error('decode'))
    r.readAsDataURL(file)
  })
}

const isPdf = (f) => f.type === 'application/pdf' || /\.pdf$/i.test(f.name || '')

// ── component ─────────────────────────────────────────────────────────────

export default function BillCheck(props) {
  // Logo = the page's CarrierLogo (passed in so the logo look stays in one place).
  const { lang, Logo, sid, src, campaign, onCarrier, onTab: goTab } = props
  const c = COPY[lang] || COPY.he
  const r = c.res
  const [stage, setStage] = useState('start')   // start | reading | edit | done
  const [mode, setMode] = useState(null)         // 'scan' | 'manual'
  const [files, setFiles] = useState([])         // [{kind, name, type, data, preview?}]
  const [preparing, setPreparing] = useState(false)
  const [consent, setConsent] = useState(false)
  const [err, setErr] = useState('')
  const [readStep, setReadStep] = useState(0)
  const [form, setForm] = useState(null)
  const [meta, setMeta] = useState(null)         // {billing_period, total_amount, confidence}
  const [result, setResult] = useState(null)
  const [editing, setEditing] = useState(false)
  const [busy, setBusy] = useState(false)
  // Anonymous-stats key from the server: a correction in this visit replaces the
  // bill's stats row instead of adding a second one (bill_stats.py).
  const [statKey, setStatKey] = useState(null)
  const tracked = useRef(false)
  const resultRef = useRef(null)
  const ctx = { lang, sid, src: src || undefined, campaign: campaign || undefined }

  // Rotating progress text while the bill is read (20-60s).
  useEffect(() => {
    if (stage !== 'reading') return undefined
    const id = setInterval(() => setReadStep((s) => Math.min(s + 1, c.reading.length - 1)), 7000)
    return () => clearInterval(id)
  }, [stage, c.reading.length])

  const errText = (e) => {
    if (e && c.err[e.message]) return c.err[e.message]
    if (e && e.status === 429) return c.err.rate
    return c.err.generic
  }

  const onPick = async (e) => {
    const list = Array.from(e.target.files || [])
    e.target.value = ''
    if (!list.length) return
    setErr('')
    const pdfs = list.filter(isPdf)
    if (pdfs.length) {
      // One PDF stands alone: it replaces whatever was picked before.
      if (pdfs.length > 1 || pdfs.length !== list.length) { setErr(c.err.too_many); return }
      if (pdfs[0].size > MAX_PDF_BYTES) { setErr(c.err.too_large); return }
      setPreparing(true)
      try {
        const data = await readBase64(pdfs[0])
        setFiles([{ kind: 'pdf', name: pdfs[0].name, type: 'application/pdf', data }])
      } catch { setErr(c.err.decode) } finally { setPreparing(false) }
      return
    }
    const keep = files.filter((f) => f.kind === 'img')   // images replace a PDF
    if (keep.length + list.length > MAX_IMAGES) { setErr(c.err.too_many); return }
    setPreparing(true)
    try {
      const out = []
      for (const f of list) out.push({ kind: 'img', name: f.name || 'image', ...(await imageToJpeg(f)) })
      setFiles([...keep, ...out].slice(0, MAX_IMAGES))
    } catch { setErr(c.err.decode) } finally { setPreparing(false) }
  }

  const scrollToResult = () => setTimeout(() => {
    if (resultRef.current) resultRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, 60)

  const scan = () => {
    if (!files.length) { setErr(c.err.no_files); return }
    if (!consent) { setErr(c.err.consent); return }
    setErr('')
    setReadStep(0)
    setStage('reading')
    api.mobileBillScan({ files: files.map(({ type, data }) => ({ type, data })), consent: true, ...ctx })
      .then((d) => {
        setForm(toForm(d.bill))
        setMeta({ billing_period: d.bill.billing_period, total_amount: d.bill.total_amount, confidence: d.bill.confidence })
        setResult(d.result)
        setStatKey(d.stat_key || null)
        setMode('scan')
        setEditing(d.bill.confidence === 'low')
        setStage('done')
        setFiles([])
        scrollToResult()
      })
      .catch((e) => { setStage('start'); setErr(errText(e)) })
  }

  const startManual = () => {
    setErr('')
    setMode('manual')
    setForm({ carrier: '', lines: [emptyLine()] })
    setMeta(null)
    setResult(null)
    setStatKey(null)
    setEditing(true)
    setStage('edit')
  }

  const compute = () => {
    const bill = { ...fromForm(form), billing_period: meta?.billing_period ?? null, total_amount: meta?.total_amount ?? null }
    if (!bill.lines.some((ln) => ln.monthly_price != null)) { setErr(c.err.no_price); return }
    setErr('')
    setBusy(true)
    const track = mode === 'manual' && !tracked.current
    api.mobileBillRecommend({ bill, track, mode, stat_key: statKey || undefined, ...ctx })
      .then((d) => {
        if (track) tracked.current = true
        if (d.stat_key) setStatKey(d.stat_key)
        setResult(d.result)
        setStage('done')
        if (mode === 'scan') setEditing(false)
        scrollToResult()
      })
      .catch((e) => setErr(errText(e)))
      .finally(() => setBusy(false))
  }

  const reset = () => {
    setStage('start'); setMode(null); setForm(null); setMeta(null); setResult(null)
    setStatKey(null); setEditing(false); setErr(''); setFiles([])
  }

  const setLine = (i, patch) => setForm((f) => ({ ...f, lines: f.lines.map((ln, j) => (j === i ? { ...ln, ...patch } : ln)) }))
  const addLine = () => setForm((f) => (f.lines.length >= MAX_LINES ? f : { ...f, lines: [...f.lines, emptyLine()] }))
  const removeLine = (i) => setForm((f) => ({ ...f, lines: f.lines.filter((_, j) => j !== i) }))

  // Leaving for another tab: this component stays mounted (hidden), so the
  // result is still here on return; scroll up so the new tab starts in view.
  const onTab = (v) => {
    goTab(v)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const nets = (ids) => (ids || []).map((h) => carrierLabel(h)).join(lang === 'he' ? ' או ' : ' or ')

  // ── pieces ──────────────────────────────────────────────────────────────

  const lineTitle = (i, name) => (
    <>{fill(c.line, { n: i + 1 })}{name ? <> · <bdi>{name}</bdi></> : null}</>
  )

  const priceBlock = (o) => (
    <>
      <div className="price-main" dir="ltr">₪{money(o.promo_price != null && o.promo_months ? o.promo_price : o.price)}</div>
      <div className="price-sub">
        {o.promo_price != null && o.promo_months
          ? fill(r.promo, { p: money(o.promo_price), m: o.promo_months, price: money(o.price) })
          : r.perMonth}
      </div>
    </>
  )

  const optTags = (o, knownNet) => {
    const tags = []
    tags.push(<span key="gb" className="tag">{o.unlimited || o.data_gb == null ? r.tags.unl : `${gbStr(o.data_gb)}GB`}</span>)
    if (o.five_g) tags.push(<span key="5g" className="tag" dir="ltr">5G</span>)
    if (o.same_network) tags.push(<span key="net" className="tag ok">{r.tags.same}</span>)
    else if (knownNet && o.networks && o.networks.length) tags.push(<span key="net" className="tag">{fill(r.tags.net, { net: nets(o.networks) })}</span>)
    if (o.roaming) tags.push(<span key="roam" className="tag">{r.tags.roam}</span>)
    if (o.conditional_lines) tags.push(<span key="cl" className="tag warn">{fill(r.tags.lines, { n: o.conditional_lines })}</span>)
    return tags
  }

  const recCard = (lo, curNets) => {
    const o = lo.recommended
    const knownNet = curNets.length > 0
    let reason
    if (lo.reason === 'same_network') reason = fill(r.reason.same_network, { net: nets(curNets) })
    else if (lo.reason === 'same_carrier') reason = fill(r.reason.same_carrier, { carrier: carrierLabel(o.carrier) })
    else reason = knownNet ? fill(r.reason.cheapest, { net: nets(o.networks) }) : r.reason.cheapest_unknown
    return (
      <div className="bill-opt rec">
        <span className="bill-badge">{r.rec}</span>
        <div className="deal-row">
          <Logo carrier={o.carrier} />
          <div style={{ flex: 1, minWidth: 0 }}>
            <div className="deal-provider"><bdi>{carrierLabel(o.carrier)}</bdi></div>
            <div className="deal-name"><bdi>{o.plan_name}</bdi></div>
          </div>
          <div style={{ textAlign: 'end', flex: 'none' }}>{priceBlock(o)}</div>
        </div>
        <div className="tags" style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 }}>{optTags(o, knownNet)}</div>
        <p className="bill-p">{reason}</p>
        <div className="bill-save">{fill(r.saving, { n: money0(o.saving_annual) })}</div>
        <div className="cov-small" style={{ marginTop: 2 }}>{fill(r.firstYear, { n: money0(o.annual) })}</div>
        <div className="bill-acts">
          <button type="button" className="get" onClick={() => onCarrier({ carrier: o.carrier })}>
            {fill(r.goto, { carrier: carrierLabel(o.carrier) })} ↗
          </button>
          {!o.same_network && lo.reason !== 'same_carrier' && (
            <button type="button" className="ghost" onClick={() => onTab('coverage')}>{r.coverage}</button>
          )}
        </div>
      </div>
    )
  }

  const lineResult = (lo, i, many, curNets) => {
    const own = lo.options && lo.options.same_carrier
    const showOwn = own && lo.reason !== 'same_carrier' && own.saving_annual > 0
      && (!lo.recommended || lo.recommended.id !== own.id)
    const alts = (lo.alternatives || []).filter((o) => !lo.recommended || o.id !== lo.recommended.id)
    const basis = r.basis[lo.need_basis] ? fill(r.basis[lo.need_basis], { n: gbStr(lo.need_gb) }) : ''
    return (
      <div className="card bill-lcard" key={i}>
        {many && <div className="bill-ltitle">{lineTitle(i, lo.plan_name)}</div>}
        {lo.current_monthly != null && (
          <div className="cov-small" style={{ marginTop: many ? 4 : 0 }}>
            {fill(r.current, { m: money(lo.current_monthly), y: money0(lo.current_annual) })}
          </div>
        )}
        {lo.need_basis && lo.verdict !== 'missing_price' && (
          <div className="cov-small" style={{ marginTop: 2 }}>
            {lo.need_basis !== 'kosher' && <>{fill(r.need, { n: gbStr(lo.need_gb) })} · </>}{basis}
          </div>
        )}
        {lo.recommended ? recCard(lo, curNets) : (
          <p className="bill-p" style={{ fontWeight: 700, color: 'var(--ink)', marginTop: 10 }}>{r.verdict[lo.verdict] || ''}</p>
        )}
        {showOwn && (
          <p className="bill-p">{fill(r.ownPlan, { plan: own.plan_name, p: money(own.price), s: money0(own.saving_annual) })}</p>
        )}
        {alts.length > 0 && (
          <>
            <div className="bill-sub-h">{r.alts}</div>
            <div>
              {alts.map((o) => (
                <button type="button" className="bill-alt" key={o.id} onClick={() => onCarrier({ carrier: o.carrier })}>
                  <Logo carrier={o.carrier} />
                  <div className="bill-alt-mid">
                    <div className="bill-alt-name">
                      <bdi>{carrierLabel(o.carrier)}</bdi>
                      {o.same_network && <span className="tag ok" style={{ marginInlineStart: 6 }}>{r.tags.same}</span>}
                    </div>
                    <div className="bill-alt-plan"><bdi>{o.plan_name}</bdi></div>
                  </div>
                  <div className="bill-alt-end">
                    <div className="bill-alt-price" dir="ltr">₪{money(o.promo_price != null && o.promo_months ? o.promo_price : o.price)}</div>
                    <div className="bill-alt-save">{fill(r.savingShort, { n: money0(o.saving_annual) })}</div>
                  </div>
                </button>
              ))}
            </div>
          </>
        )}
      </div>
    )
  }

  const insightText = (x, many) => {
    const pre = many && x.line != null ? fill(r.linePrefix, { n: x.line + 1 }) : ''
    switch (x.kind) {
      case 'discount_ends': return pre + fill(r.ins.discount_ends, { end: monthStr(x.end), p: money(x.price), lp: money(x.list_price) })
      case 'discount_unknown_end': return pre + fill(r.ins.discount_unknown_end, { p: money(x.price), lp: money(x.list_price) })
      case 'device': return pre + fill(r.ins.device, { m: money(x.monthly), left: x.left ? fill(r.ins.deviceLeft, { n: x.left }) : '' })
      case 'oversized': return pre + fill(r.ins.oversized, { used: gbStr(x.used), allow: gbStr(x.allowance) })
      case 'usage_unknown': return pre + r.ins.usage_unknown
      case 'roaming': return fill(r.ins.roaming, { n: money(x.amount) })
      case 'addons': return fill(r.ins.addons, { names: (x.names || []).join(', '), m: x.monthly ? fill(r.ins.addonsM, { n: money(x.monthly) }) : '' })
      default: return ''
    }
  }

  const lineSummary = (ln, i, many) => {
    const parts = []
    parts.push(ln.monthly_price !== '' ? fill(c.lineSum, { p: money(ln.monthly_price) }) : c.priceMissing)
    parts.push(ln.data_unlimited ? c.gbUnl : ln.data_allowance_gb !== '' ? `${gbStr(ln.data_allowance_gb)}GB` : c.gbUnknown)
    if (ln.data_used_gb !== '') parts.push(fill(c.usedSum, { n: gbStr(ln.data_used_gb) }))
    if (ln.line_type !== 'phone') parts.push(c.types[ln.line_type])
    return (
      <div className="bill-sum-line" key={i}>
        {many || ln.plan_name ? <b>{lineTitle(i, ln.plan_name)}: </b> : null}
        {parts.join(' · ')}
      </div>
    )
  }

  // ── form ────────────────────────────────────────────────────────────────

  const formCard = () => (
    <div className="card" style={{ marginTop: 12 }}>
      {mode === 'manual' && (
        <>
          <h3 className="sec" style={{ marginBottom: 4 }}>{c.manualTitle}</h3>
          <p className="bill-tip" style={{ marginTop: 0, marginBottom: 6 }}>{c.manualSub}</p>
        </>
      )}
      <div className="bill-field">
        <label htmlFor="bill-carrier">{c.carrier}</label>
        <select id="bill-carrier" className="rem-input" value={form.carrier}
          onChange={(e) => setForm((f) => ({ ...f, carrier: e.target.value }))}>
          <option value="">{c.carrierUnknown}</option>
          {CARRIERS.map((id) => <option key={id} value={id}>{carrierLabel(id)}</option>)}
        </select>
      </div>
      {form.lines.map((ln, i) => {
        const id = (k) => `bill-${i}-${k}`
        return (
          <div className="bill-line" key={i} role="group" aria-labelledby={id('h')}>
            <div className="bill-line-head">
              <b id={id('h')}>{fill(c.line, { n: i + 1 })}</b>
              {form.lines.length > 1 && (
                <button type="button" className="bill-link" onClick={() => removeLine(i)}>{c.removeLine}</button>
              )}
            </div>
            <div className="bill-grid">
              <div className="bill-field full">
                <label htmlFor={id('name')}>{c.planName}</label>
                <input id={id('name')} className="rem-input" value={ln.plan_name} maxLength={80}
                  onChange={(e) => setLine(i, { plan_name: e.target.value })} />
              </div>
              <div className="bill-field">
                <label htmlFor={id('price')}>{c.price}</label>
                <input id={id('price')} className="rem-input" type="number" inputMode="decimal" dir="ltr"
                  min="0" max="1000" step="0.01" value={ln.monthly_price}
                  onChange={(e) => setLine(i, { monthly_price: e.target.value })} />
              </div>
              <div className="bill-field">
                <label htmlFor={id('type')}>{c.lineType}</label>
                <select id={id('type')} className="rem-input" value={ln.line_type}
                  onChange={(e) => setLine(i, { line_type: e.target.value })}>
                  {Object.entries(c.types).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
              </div>
              {ln.line_type !== 'kosher' && (
                <>
                  <div className="bill-field">
                    <label htmlFor={id('allow')}>{c.allowance}</label>
                    <input id={id('allow')} className="rem-input" type="number" inputMode="decimal" dir="ltr"
                      min="0" step="any" value={ln.data_unlimited ? '' : ln.data_allowance_gb} disabled={ln.data_unlimited}
                      onChange={(e) => setLine(i, { data_allowance_gb: e.target.value })} />
                    <label className="rem-check">
                      <input type="checkbox" checked={ln.data_unlimited}
                        onChange={(e) => setLine(i, { data_unlimited: e.target.checked })} />
                      <span>{c.unlimited}</span>
                    </label>
                  </div>
                  <div className="bill-field">
                    <label htmlFor={id('used')}>{c.used}</label>
                    <input id={id('used')} className="rem-input" type="number" inputMode="decimal" dir="ltr"
                      min="0" step="any" value={ln.data_used_gb} aria-describedby={id('used-h')}
                      onChange={(e) => setLine(i, { data_used_gb: e.target.value })} />
                    <div className="rem-hint" id={id('used-h')}>{c.usedHint}</div>
                  </div>
                  <div className="bill-field full">
                    <label className="rem-check" style={{ marginTop: 0 }}>
                      <input type="checkbox" checked={ln.is_5g} onChange={(e) => setLine(i, { is_5g: e.target.checked })} />
                      <span>{c.fiveG}</span>
                    </label>
                  </div>
                </>
              )}
              <div className="full">
                <button type="button" className="bill-link" aria-expanded={ln.more}
                  onClick={() => setLine(i, { more: !ln.more })}>{c.more}</button>
              </div>
              {ln.more && (
                <>
                  <div className="bill-field">
                    <label htmlFor={id('lp')}>{c.listPrice}</label>
                    <input id={id('lp')} className="rem-input" type="number" inputMode="decimal" dir="ltr"
                      min="0" step="0.01" value={ln.list_price}
                      onChange={(e) => setLine(i, { list_price: e.target.value })} />
                  </div>
                  <div className="bill-field">
                    <label htmlFor={id('end')}>{c.discountEnd}</label>
                    <input id={id('end')} className="rem-input" type="month" dir="ltr" value={ln.discount_end}
                      onChange={(e) => setLine(i, { discount_end: e.target.value })} />
                  </div>
                  <div className="bill-field">
                    <label htmlFor={id('min')}>{c.minutes}</label>
                    <input id={id('min')} className="rem-input" type="number" inputMode="numeric" dir="ltr"
                      min="0" step="1" value={ln.minutes_used}
                      onChange={(e) => setLine(i, { minutes_used: e.target.value })} />
                  </div>
                  <div className="bill-field">
                    <label htmlFor={id('dev')}>{c.device}</label>
                    <input id={id('dev')} className="rem-input" type="number" inputMode="decimal" dir="ltr"
                      min="0" step="0.01" value={ln.device_installment}
                      onChange={(e) => setLine(i, { device_installment: e.target.value })} />
                  </div>
                  <div className="bill-field">
                    <label htmlFor={id('left')}>{c.deviceLeft}</label>
                    <input id={id('left')} className="rem-input" type="number" inputMode="numeric" dir="ltr"
                      min="0" max="72" step="1" value={ln.device_installments_left}
                      onChange={(e) => setLine(i, { device_installments_left: e.target.value })} />
                  </div>
                </>
              )}
            </div>
          </div>
        )
      })}
      {form.lines.length < MAX_LINES && (
        <button type="button" className="ghost bill-wide" style={{ marginTop: 12 }} onClick={addLine}>{c.addLine}</button>
      )}
      {err && <div className="rem-err" role="alert">{err}</div>}
      <button type="button" className="rem-submit" disabled={busy} onClick={compute}>
        {busy ? c.computing : result ? c.recompute : c.compute}
      </button>
    </div>
  )

  // ── render ──────────────────────────────────────────────────────────────

  const h = result && result.household
  const curNets = (result && result.current_networks) || []
  const manyLines = Boolean(result && result.lines && result.lines.length > 1)
  const minSave = h && !h.partial ? Math.max(result.thresholds?.min_saving_year ?? 60, (result.thresholds?.min_saving_share ?? 0.08) * h.current_annual) : 0
  // "All lines at X" only adds something when the per-line picks are not
  // already all at X, or when X's multi-line deal beats them.
  const recCarriers = new Set(((result && result.lines) || []).map((lo) => lo.recommended && lo.recommended.carrier).filter(Boolean))
  const showSingle = Boolean(h && h.best_single) && (recCarriers.size !== 1 || !recCarriers.has(h.best_single.carrier)
    || h.best_single.annual < h.best_annual - 1)
  const insights = ((result && result.insights) || []).map((x) => ({ x, text: insightText(x, manyLines) })).filter((o) => o.text)

  return (
    <section className="reveal">
      <style>{CSS}</style>
      <h2 className="sec">{c.title}</h2>

      {stage === 'start' && (
        <>
          <p style={{ fontSize: 13, color: 'var(--sub)', fontWeight: 600, marginTop: -6, marginBottom: 12, lineHeight: 1.55 }}>{c.sub}</p>
          <div className="card">
            <div className="bill-pick">
              <label className="get">
                <input type="file" accept="image/*" capture="environment" onChange={onPick} disabled={preparing} />
                {c.photo}
              </label>
              <label className="cov-ghost">
                <input type="file" accept="image/*,application/pdf" multiple onChange={onPick} disabled={preparing} />
                {c.file}
              </label>
            </div>
            <p className="bill-tip">{c.tip}</p>
            {preparing && <p className="bill-tip" role="status">{c.preparing}</p>}
            {files.length > 0 && (
              <div className="bill-files">
                {files.map((f, i) => (
                  <div className="bill-file" key={`${f.name}-${i}`}>
                    {f.kind === 'pdf' ? <div className="pdf" aria-hidden="true">PDF</div> : <img src={f.preview} alt="" />}
                    <span dir="auto">{f.name}</span>
                    <button type="button" onClick={() => setFiles((prev) => prev.filter((_, j) => j !== i))}
                      aria-label={`${c.remove} ${f.name}`}>{c.remove}</button>
                  </div>
                ))}
              </div>
            )}
            {files.length > 0 && (
              <>
                <label className="rem-check" style={{ marginTop: 14, alignItems: 'flex-start' }}>
                  <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)}
                    aria-required="true" style={{ marginTop: 2 }} />
                  <span>{c.consent}</span>
                </label>
                <button type="button" className="rem-submit" disabled={preparing} onClick={scan}>{c.analyze}</button>
              </>
            )}
            {err && <div className="rem-err" role="alert">{err}</div>}
            <div className="rem-privacy">
              {c.privacy}{' '}
              <a href={`/privacy${lang === 'en' ? '?lang=en' : ''}`} target="_blank" rel="noopener noreferrer"
                style={{ color: 'var(--c1)' }}>{c.privacyL}</a>
            </div>
            <div className="bill-or">{c.or}</div>
            <button type="button" className="ghost bill-wide" onClick={startManual}>{c.manual}</button>
          </div>
        </>
      )}

      {stage === 'reading' && (
        <div className="card">
          <div className="splash" role="status" style={{ minHeight: 200 }}>
            <div className="spin" aria-hidden="true" />
            <div style={{ fontWeight: 700 }}>{c.reading[readStep]}</div>
            <div className="cov-small">{c.readingSub}</div>
          </div>
        </div>
      )}

      {(stage === 'edit' || stage === 'done') && form && (
        <>
          {mode === 'scan' && (
            <div className="card">
              <h3 className="sec" style={{ marginBottom: 6 }}>{c.readTitle}</h3>
              <div className="cov-small">
                {form.carrier ? <bdi>{carrierLabel(form.carrier)}</bdi> : c.carrierUnknown}
                {meta && meta.billing_period ? <> · {fill(c.period, { p: monthStr(meta.billing_period) })}</> : null}
                {meta && meta.total_amount != null ? <> · {fill(c.total, { n: money(meta.total_amount) })}</> : null}
              </div>
              <div style={{ marginTop: 8 }}>
                {form.lines.map((ln, i) => lineSummary(ln, i, form.lines.length > 1))}
              </div>
              {meta && meta.confidence === 'low' && <div className="bill-warn">{c.lowConf}</div>}
              <div className="bill-acts">
                <button type="button" className="ghost" aria-expanded={editing}
                  onClick={() => setEditing((v) => !v)}>{editing ? c.closeEdit : c.edit}</button>
                <button type="button" className="ghost" onClick={reset}>{c.again}</button>
              </div>
            </div>
          )}

          {editing && formCard()}

          <div ref={resultRef} aria-live="polite">
            {result && (
              <>
                <div className="card" style={{ marginTop: 12 }}>
                  {!h ? <p className="bill-p" style={{ marginTop: 0 }}>{r.noPrice}</p> : h.partial ? (
                    <p className="bill-p" style={{ marginTop: 0 }}>{fill(r.partial, { n: h.missing_price_lines, t: h.lines })}</p>
                  ) : (
                    <>
                      <div className={`bill-head${h.verdict !== 'stay' ? ' good' : ''}`}>
                        {h.verdict === 'switch' ? fill(r.saveSwitch, { n: money0(h.saving_annual) })
                          : h.verdict === 'change_plan' ? fill(r.saveChange, { n: money0(h.saving_annual) })
                          : r.stay}
                      </div>
                      <p className="bill-p">
                        {fill(r.today, { y: money0(h.current_annual), m: money(h.current_monthly) })}{' '}
                        {h.verdict !== 'stay' ? fill(r.withRec, { y: money0(h.best_annual) }) : fill(r.staySub, { n: money0(minSave) })}
                      </p>
                      {h.best_single && showSingle && (
                        <p className="bill-p">
                          {fill(r.single, { n: h.lines, carrier: carrierLabel(h.best_single.carrier), y: money0(h.best_single.annual), s: money0(h.best_single.saving_annual) })}
                          {h.best_single.same_network
                            ? <span className="tag ok" style={{ marginInlineStart: 6 }}>{r.tags.same}</span>
                            : curNets.length > 0 && h.best_single.picks && h.best_single.picks[0] && (
                              <span className="tag" style={{ marginInlineStart: 6 }}>{fill(r.tags.net, { net: nets(h.best_single.picks[0].networks) })}</span>
                            )}
                        </p>
                      )}
                    </>
                  )}
                </div>

                {result.lines.map((lo, i) => lineResult(lo, i, manyLines, curNets))}

                {insights.length > 0 && (
                  <div className="card" style={{ marginTop: 12 }}>
                    <h3 className="sec" style={{ marginBottom: 10 }}>{r.insTitle}</h3>
                    <ul className="bill-ins">
                      {insights.map(({ x, text }, i) => (
                        <li key={i}>
                          {text}
                          {x.kind === 'roaming' && (
                            <> <button type="button" className="bill-link" onClick={() => onTab('roaming')}>{r.ins.roamingBtn}</button></>
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                <p className="cov-note">
                  {r.note}{result.prices_updated_at ? ` ${fill(r.updated, { d: dayStr(result.prices_updated_at) })}` : ''}
                </p>
                {mode === 'manual' && (
                  <button type="button" className="ghost bill-wide" style={{ marginTop: 12 }} onClick={reset}>{c.again}</button>
                )}
              </>
            )}
          </div>
        </>
      )}
    </section>
  )
}
