// node --test src/lib/usBillParser.test.mjs
// Synthetic bill text in the layout of the big carriers' summary pages
// (no real customer data). Real bills will drift; add a case when one fails.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { parseBillText } from './usBillParser.js'

const VERIZON = `Verizon
Bill date November 12, 2026  Account number 123456789-00001
JANE DOE
125 MAIN ST
SPRINGFIELD, IL 62704-1234
Questions? Call 1-800-922-0204
Your bill this month
Last bill $201.18  Payment - thank you -$201.18
This month's charges $187.42
Total amount due $187.42
Lines on this account
Jane (217) 555-0101  Unlimited Plus   $45.00
Device payment agreement 14 of 36   $27.78
Remaining device balance $611.16
Tom 217-555-0188  Unlimited Welcome   $30.00
Mia 217.555.0142  Unlimited Welcome   $30.00
Data used 18.4 GB
Surcharges, taxes and gov fees $26.86`

const TMOBILE = `T-Mobile
Statement for: JOHN SMITH  Account: 987654321
4400 OAK AVE, AUSTIN, TX 78745
Monthly charges ... $140.00
Equipment installment plan  $33.34
Total due $187.11
Need help? Dial 611 or 1-877-746-0909
LINES
(512) 555-0198 Essentials
(512) 555-0177 Essentials
High-speed data up to 50GB
12,800 MB used`

const VISIBLE = `Visible
Visible is a Verizon company
Account summary
Plan: Visible+   1 line
Amount due $45.00
Ship to: 9 ELM RD, PORTLAND, OR 97201
Data usage 7.2 GB`

const METRO = `Metro by T-Mobile
Your account
Total amount due $105.00
Lines (3)
Customer care 1-888-863-8768
(305) 555-0101 (305) 555-0102 (305) 555-0103
MIAMI, FL 33101`

test('verizon summary page', () => {
  const r = parseBillText(VERIZON)
  assert.equal(r.carrier, 'verizon')
  assert.equal(r.total, 187.42) // this month's charges, not the last bill
  assert.equal(r.lines, 3) // 3 line numbers, support number ignored
  assert.equal(r.device, 27.78) // the installment, not the remaining balance
  assert.equal(r.dataGb, 18.4)
  assert.equal(r.zip, '62704')
  assert.equal(r.taxes, 26.86)
})

test('t-mobile: monthly charges, MB usage, allowance ignored', () => {
  const r = parseBillText(TMOBILE)
  assert.equal(r.carrier, 'tmobile')
  assert.equal(r.total, 140)
  assert.equal(r.lines, 2)
  assert.equal(r.device, 33.34)
  assert.equal(r.dataGb, 12.5)
  assert.equal(r.zip, '78745')
})

test('a sub-brand beats its parent company footer', () => {
  const r = parseBillText(VISIBLE)
  assert.equal(r.carrier, 'visible')
  assert.equal(r.lines, 1)
  assert.equal(r.total, 45)
  assert.equal(r.dataGb, 7.2)
  assert.equal(r.zip, '97201')
})

test('metro is not counted as t-mobile; explicit line count wins', () => {
  const r = parseBillText(METRO)
  assert.equal(r.carrier, 'metro')
  assert.equal(r.lines, 3)
  assert.equal(r.total, 105)
  assert.equal(r.device, null)
})

// A cable company's home internet bill (the mobile bill comes separately)
const HOME = `Account Number 0000 00 000 0000000
Your bill at a glance
For 1 SAMPLE ST, DENVER, CO,
80202-0000
Regular monthly charges Page 3 $114.00
Taxes, fees and other charges Page 3 $0.68
Amount due $114.68
My Xfinity plan $89.00
Internet: Fast $89.00
Add ons $25.00
xFi Complete $25.00
Streaming TV Box Rental Included
Mobile services
you are not paying a monthly $25/ phone line access fee with your Xfinity Mobile service.
Internet: Download as fast as 600 Mbps`

test('a home internet bill is recognised as not a phone bill', () => {
  const r = parseBillText(HOME)
  assert.equal(r.kind, 'home')
  assert.equal(parseBillText(VERIZON).kind, 'mobile')
})

// Older scanned Verizon layout (OCR quirks kept: missing spaces, "Verlzon")
const VERIZON_OLD = `Monthly Charges $192.99
Verlzon Wireless' Surcharges
and Other Charges & Credits $7.06
Taxes, Governmental Surcharges &Fees $13.66
TotalCurrent Charges $213.71
TotalCharges Due by December 11,2013 $ 213.71
Total bill for 4 phones must be prorated
Verizon Wireless
SHARE EVERY UNL TLK&TXT 2GB
Data
Gigabyte Usage gigabytes! 2.000
SAMPLE CITY, GA 30101`

test('older verizon: total current charges, phone count, unit-first usage', () => {
  const r = parseBillText(VERIZON_OLD)
  assert.equal(r.carrier, 'verizon')
  assert.equal(r.total, 213.71) // not the pre-tax "Monthly Charges"
  assert.equal(r.lines, 4)
  assert.equal(r.taxes, 13.66)
  assert.equal(r.dataGb, 2)
})

// AT&T first page: summary table + usage summary + remittance address
const ATT = `Account number: 000000000
AT&T MOBILITY
PO Box 6416
Carol Stream, IL 60197-6416
Total services $195.69
Total due $195.69
Monthly charges
Plan Equipment
Company
fees &
surcharges
Government
fees
& taxes Total
508.579. 1212
2 $50.00 - $4.06 $1.92 $55.98
508.873. 3434
3 $50.00 $27.78 $4.05 $1.91 $83.74
508.873. 5656
3 $50.00 - $4.06 $1.91 $55.97
Total $150.00 $27.78 $12.17 $5.74 $195.69
Usage summary (Oct 03 - Nov 02)
Number User Data (allowance) Text (allowance) Talk (allowance)
508.579. 1212 3.05GB (unlimited) 247 (unlimited) 524 (unlimited)
508.873. 3434 11.68GB (unlimited) 477 (unlimited) 556 (unlimited)
27.30GB (unlimited) 79 (unlimited) 165 (unlimited)
Phone, 508.579. 1212
Monthly charges Nov 03 - Dec 02
1. Unlimited Elite - 3 Lines $60.00`

test('at&t: summary table columns, usage summary, remittance zip skipped', () => {
  const r = parseBillText(ATT)
  assert.equal(r.carrier, 'att')
  assert.equal(r.lines, 3)
  assert.equal(r.total, 195.69)
  assert.equal(r.device, 27.78) // Equipment column
  assert.equal(r.taxes, 17.91) // company surcharges + government taxes, not a phone number
  assert.equal(r.dataGb, 42) // 3.05 + 11.68 + 27.30
  assert.equal(r.zip, null) // only AT&T's PO Box address is on this page
})

// Older T-Mobile bill: label column then amount column, plus an itemized call log
const TMOBILE_OLD = `Summary
Total Current Charges $93.11
Current Charges Due By 2/07/13
Grand Total $93.11
Item
Previous Balance
Pmt Rec'd - Thank You
Monthly Recurring Chgs
Credits & Adjustments
Usage Charges
Other Charges
Taxes & Surcharges
Amount
96.71
(96.71)
-
73.32
(10.00)
9.99
4.83
14.97
Customer Service Number: 1-800-937-8997
T-Mobile
Itemized details for: 212-555-0100
Date Destination Time Number Call Type Minutes Airtime Toll Total
12/26/12 Hempstead, NY 7:25 PM 516-555-0101 2 - - -
12/27/12 Mineola, NY 5:35 PM 516-555-0102 (F) 4 - - -
Incoming 9:28 PM 516-555-0103
1/06/13 Rochester, NY 9:32 PM 585-555-0104`

test('older t-mobile: column taxes, called numbers are not lines', () => {
  const r = parseBillText(TMOBILE_OLD)
  assert.equal(r.carrier, 'tmobile')
  assert.equal(r.total, 93.11)
  assert.equal(r.taxes, 14.97)
  assert.equal(r.lines, 1) // only the itemized line, not the 4 numbers it called
})

// Sprint (now T-Mobile): labels with dot leaders, amounts in a column, "Total $85.97"
const SPRINT = `Sprint
Bill Period Bill Date
Nov 05- Dec 04 Dec 08,2013
Surcharges..........................................................................
Government Taxes & Fees............................................................
Total
$78.39
$3.73
$3.85
$85.97 Total $85.97 (2C)`

// Verizon 2018+ layout: the total stands alone above "Due <date>"
const VERIZON_NEW = `Questions? Visit vzw.com/contactus
This example includes a shared plan with 2 mobile lines.
The Verizon Plan Large 6GB $48.00
Surcharges $3.94
Taxes and government fees $4.10
$124.87
Due December 2
Billing period Oct 8, 2018 to Nov 7, 2018 | Account# 0000000-00001
Monthly charges $116.83 Monthly charges $116.83`

// AT&T guide: "Total services $ 145.49", device named only as "APPLE16GB"
const ATT_V0 = `Account number: 000000000
Total services $ 145.49
Total due
Monthly charges Oct 08 – Nov 07
4. APPLE16GB – Installment Plan 20 of 24 $27.09
AT&T Wireless`

// AT&T DIRECTV: a TV bill with a phone number on it
const DIRECTV = `AT&T DIRECTV
Account number 000000000
Amount due $187.53
Your phone number 314-555-0100
Premier package with HD DVR service
Receiver fees, additional channels, premium movie channels
TV service from DIRECTV
Wireless offers from AT&T`

// A price sheet: no total, no billing words
const PRICE_SHEET = `Verizon Wireless Pricing Sheet
Monthly Anytime Voice Minutes, billing cycle
100 $23.98 $2.00
200 $27.29 $2.00
Data overage is $15/GB, unused allowance does not carry to the next billing cycle`

test('sprint is read as t-mobile, last-resort total', () => {
  const r = parseBillText(SPRINT)
  assert.equal(r.carrier, 'tmobile')
  assert.equal(r.total, 85.97)
})

test('verizon 2018+ layout: total above "Due", "2 mobile lines"', () => {
  const r = parseBillText(VERIZON_NEW)
  assert.equal(r.total, 124.87) // not the pre-tax "Monthly charges $116.83"
  assert.equal(r.lines, 2)
  assert.equal(r.kind, 'mobile')
})

test('at&t: total services, installment plan without a device word', () => {
  const r = parseBillText(ATT_V0)
  assert.equal(r.total, 145.49)
  assert.equal(r.device, 27.09)
})

test('a tv bill and a price sheet are not phone bills', () => {
  assert.equal(parseBillText(DIRECTV).kind, 'home')
  assert.equal(parseBillText(PRICE_SHEET).kind, 'other')
  for (const s of [VERIZON, TMOBILE, VISIBLE, METRO, VERIZON_OLD, ATT, TMOBILE_OLD]) {
    assert.equal(parseBillText(s).kind, 'mobile')
  }
})

test('unrelated text reads nothing', () => {
  const r = parseBillText('Hello world, this is not a phone bill.')
  assert.deepEqual(r.found, [])
})
