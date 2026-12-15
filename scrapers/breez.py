"""breez scraper (extracted from scraper.py).

Extracted from scraper.py by scripts/split_monolith.py (2026-09).
Names defined in scraper.py are referenced as `core.<name>` (late-bound) so
monkeypatching `scraper.<name>` in tests keeps working; scraper.py re-exports
everything defined here.
"""
import scraper as core  # noqa: E402  (the monolith; imported at its bottom)
logger = core.logger


BREEZ_EN_TO_HEBREW = {
    # Countries
    "Canada": "\u05e7\u05e0\u05d3\u05d4",
    "United States of America": "\u05d0\u05e8\u05e6\u05d5\u05ea \u05d4\u05d1\u05e8\u05d9\u05ea",
    "Morocco": "\u05de\u05e8\u05d5\u05e7\u05d5",
    "Turkey": "\u05d8\u05d5\u05e8\u05e7\u05d9\u05d4",
    "United Kingdom": "\u05d1\u05e8\u05d9\u05d8\u05e0\u05d9\u05d4",
    "Spain": "\u05e1\u05e4\u05e8\u05d3",
    "United Arab Emirates": "\u05d0\u05d9\u05d7\u05d5\u05d3 \u05d4\u05d0\u05de\u05d9\u05e8\u05d5\u05d9\u05d5\u05ea",
    "Italy": "\u05d0\u05d9\u05d8\u05dc\u05d9\u05d4",
    "Netherlands Antilles": "\u05d0\u05e0\u05d8\u05d9\u05dc\u05d9\u05dd \u05d4\u05d5\u05dc\u05e0\u05d3\u05d9\u05d9\u05dd",
    "France": "\u05e6\u05e8\u05e4\u05ea",
    "Japan": "\u05d9\u05e4\u05df",
    "Switzerland": "\u05e9\u05d5\u05d5\u05d9\u05e5",
    "Mexico": "\u05de\u05e7\u05e1\u05d9\u05e7\u05d5",
    "Greece": "\u05d9\u05d5\u05d5\u05df",
    "Peru": "\u05e4\u05e8\u05d5",
    "Saudi Arabia": "\u05e2\u05e8\u05d1 \u05d4\u05e1\u05e2\u05d5\u05d3\u05d9\u05ea",
    "Indonesia": "\u05d0\u05d9\u05e0\u05d3\u05d5\u05e0\u05d6\u05d9\u05d4",
    "Thailand": "\u05ea\u05d0\u05d9\u05dc\u05e0\u05d3",
    "Australia": "\u05d0\u05d5\u05e1\u05d8\u05e8\u05dc\u05d9\u05d4",
    "Tunisia": "\u05ea\u05d5\u05e0\u05d9\u05e1\u05d9\u05d4",
    "Germany": "\u05d2\u05e8\u05de\u05e0\u05d9\u05d4",
    "Portugal": "\u05e4\u05d5\u05e8\u05d8\u05d5\u05d2\u05dc",
    "Egypt": "\u05de\u05e6\u05e8\u05d9\u05dd",
    "Northern Cyprus": "\u05e7\u05e4\u05e8\u05d9\u05e1\u05d9\u05df \u05d4\u05e6\u05e4\u05d5\u05e0\u05d9\u05ea",
    "China": "\u05e1\u05d9\u05df",
    "Brazil": "\u05d1\u05e8\u05d6\u05d9\u05dc",
    "Colombia": "\u05e7\u05d5\u05dc\u05d5\u05de\u05d1\u05d9\u05d4",
    "Costa Rica": "\u05e7\u05d5\u05e1\u05d8\u05d4 \u05e8\u05d9\u05e7\u05d4",
    "Korea Republic of": "\u05d3\u05e8\u05d5\u05dd \u05e7\u05d5\u05e8\u05d9\u05d0\u05d4",
    "Iceland": "\u05d0\u05d9\u05e1\u05dc\u05e0\u05d3",
    "Albania": "\u05d0\u05dc\u05d1\u05e0\u05d9\u05d4",
    "Hungary": "\u05d4\u05d5\u05e0\u05d2\u05e8\u05d9\u05d4",
    "Netherlands": "\u05d4\u05d5\u05dc\u05e0\u05d3",
    "Bahamas": "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05d4\u05d0\u05de\u05d4",
    "Hong Kong": "\u05d4\u05d5\u05e0\u05d2 \u05e7\u05d5\u05e0\u05d2",
    "Singapore": "\u05e1\u05d9\u05e0\u05d2\u05e4\u05d5\u05e8",
    "Ireland": "\u05d0\u05d9\u05e8\u05dc\u05e0\u05d3",
    "Cyprus": "\u05e7\u05e4\u05e8\u05d9\u05e1\u05d9\u05df",
    "Jamaica": "\u05d2'\u05de\u05d9\u05d9\u05e7\u05d4",
    "Hawaii": "\u05d4\u05d5\u05d5\u05d0\u05d9",
    "Barbados": "\u05d1\u05e8\u05d1\u05d3\u05d5\u05e1",
    "Pakistan": "\u05e4\u05e7\u05d9\u05e1\u05d8\u05df",
    "VietNam": "\u05d5\u05d9\u05d9\u05d8\u05e0\u05d0\u05dd",
    "Argentina": "\u05d0\u05e8\u05d2\u05e0\u05d8\u05d9\u05e0\u05d4",
    "India": "\u05d4\u05d5\u05d3\u05d5",
    "Canary Islands": "\u05d4\u05d0\u05d9\u05d9\u05dd \u05d4\u05e7\u05e0\u05e8\u05d9\u05d9\u05dd",
    "Dominican Republic": "\u05d4\u05e8\u05e4\u05d5\u05d1\u05dc\u05d9\u05e7\u05d4 \u05d4\u05d3\u05d5\u05de\u05d9\u05e0\u05d9\u05e7\u05e0\u05d9\u05ea",
    "South Africa": "\u05d3\u05e8\u05d5\u05dd \u05d0\u05e4\u05e8\u05d9\u05e7\u05d4",
    "Poland": "\u05e4\u05d5\u05dc\u05d9\u05df",
    "Austria": "\u05d0\u05d5\u05e1\u05d8\u05e8\u05d9\u05d4",
    "Sri Lanka": "\u05e1\u05e8\u05d9 \u05dc\u05e0\u05e7\u05d4",
    "Norway": "\u05e0\u05d5\u05e8\u05d1\u05d2\u05d9\u05d4",
    "New Zealand": "\u05e0\u05d9\u05d5 \u05d6\u05d9\u05dc\u05e0\u05d3",
    "Malaysia": "\u05de\u05dc\u05d6\u05d9\u05d4",
    "Chile": "\u05e6'\u05d9\u05dc\u05d4",
    "Croatia": "\u05e7\u05e8\u05d5\u05d0\u05d8\u05d9\u05d4",
    "Taiwan-Province of China": "\u05d8\u05d9\u05d9\u05d5\u05d5\u05d0\u05df",
    "Belgium": "\u05d1\u05dc\u05d2\u05d9\u05d4",
    "Czech Republic": "\u05e6'\u05db\u05d9\u05d4",
    "Montenegro": "\u05de\u05d5\u05e0\u05d8\u05e0\u05d2\u05e8\u05d5",
    "Ecuador": "\u05d0\u05e7\u05d5\u05d5\u05d3\u05d5\u05e8",
    "Philippines": "\u05d4\u05e4\u05d9\u05dc\u05d9\u05e4\u05d9\u05e0\u05d9\u05dd",
    "Israel": "\u05d9\u05e9\u05e8\u05d0\u05dc",
    "Antigua And Barbuda": "\u05d0\u05e0\u05d8\u05d9\u05d2\u05d5\u05d0\u05d4 \u05d5\u05d1\u05e8\u05d1\u05d5\u05d3\u05d4",
    "Denmark": "\u05d3\u05e0\u05de\u05e8\u05e7",
    "Sweden": "\u05e9\u05d1\u05d3\u05d9\u05d4",
    "Tanzania, United Republic of": "\u05d8\u05e0\u05d6\u05e0\u05d9\u05d4",
    "Cape Verde": "\u05e7\u05d9\u05d9\u05e4 \u05d5\u05e8\u05d3\u05d4",
    "Suriname": "\u05e1\u05d5\u05e8\u05d9\u05e0\u05d0\u05dd",
    "Malta": "\u05de\u05dc\u05d8\u05d4",
    "Romania": "\u05e8\u05d5\u05de\u05e0\u05d9\u05d4",
    "Bulgaria": "\u05d1\u05d5\u05dc\u05d2\u05e8\u05d9\u05d4",
    "Virgin Islands - British": "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05ea\u05d5\u05dc\u05d4 (\u05d1\u05e8\u05d9\u05d8\u05e0\u05d9\u05d4)",
    "Panama": "\u05e4\u05e0\u05de\u05d4",
    "Qatar": "\u05e7\u05d8\u05e8",
    "Saint Lucia": "\u05e1\u05e0\u05d8 \u05dc\u05d5\u05e1\u05d9\u05d4",
    "Grenada": "\u05d2\u05e8\u05e0\u05d3\u05d4",
    "Finland": "\u05e4\u05d9\u05e0\u05dc\u05e0\u05d3",
    "Mauritius": "\u05de\u05d0\u05d5\u05e8\u05d9\u05e6\u05d9\u05d5\u05e1",
    "El Salvador": "\u05d0\u05dc \u05e1\u05dc\u05d5\u05d5\u05d3\u05d5\u05e8",
    "Kenya": "\u05e7\u05e0\u05d9\u05d4",
    "Turks And Caicos Islands": "\u05d0\u05d9\u05d9 \u05d8\u05d5\u05e8\u05e7\u05e1 \u05d5\u05e7\u05d0\u05d9\u05e7\u05d5\u05e1",
    "Trinidad And Tobago": "\u05d8\u05e8\u05d9\u05e0\u05d9\u05d3\u05d3 \u05d5\u05d8\u05d5\u05d1\u05d2\u05d5",
    "Russian Federation": "\u05e8\u05d5\u05e1\u05d9\u05d4",
    "Guatemala": "\u05d2\u05d5\u05d0\u05d8\u05de\u05dc\u05d4",
    "Guernsey": "\u05d2\u05e8\u05e0\u05d6\u05d9",
    "Serbia": "\u05e1\u05e8\u05d1\u05d9\u05d4",
    "Uruguay": "\u05d0\u05d5\u05e8\u05d5\u05d2\u05d5\u05d5\u05d0\u05d9",
    "Bosnia And Herzegovina": "\u05d1\u05d5\u05e1\u05e0\u05d9\u05d4 \u05d5\u05d4\u05e8\u05e6\u05d2\u05d5\u05d1\u05d9\u05e0\u05d4",
    "Cayman Islands": "\u05d0\u05d9\u05d9 \u05e7\u05d9\u05d9\u05de\u05df",
    "Namibia": "\u05e0\u05de\u05d9\u05d1\u05d9\u05d4",
    "Algeria": "\u05d0\u05dc\u05d2'\u05d9\u05e8\u05d9\u05d4",
    "Oman": "\u05e2\u05d5\u05de\u05df",
    "Nigeria": "\u05e0\u05d9\u05d2\u05e8\u05d9\u05d4",
    "Dominica": "\u05d3\u05d5\u05de\u05d9\u05e0\u05d9\u05e7\u05d4",
    "North Macedonia": "\u05de\u05e7\u05d3\u05d5\u05e0\u05d9\u05d4 \u05d4\u05e6\u05e4\u05d5\u05e0\u05d9\u05ea",
    "Bolivia": "\u05d1\u05d5\u05dc\u05d9\u05d1\u05d9\u05d4",
    "Ghana": "\u05d2\u05d0\u05e0\u05d4",
    "Jordan": "\u05d9\u05e8\u05d3\u05df",
    "Bahrain": "\u05d1\u05d7\u05e8\u05d9\u05d9\u05df",
    "Saint Martin": "\u05e1\u05df \u05de\u05e8\u05d8\u05df",
    "Honduras": "\u05d4\u05d5\u05e0\u05d3\u05d5\u05e8\u05e1",
    "Saint Vincent And The Grenadines": "\u05e1\u05e0\u05d8 \u05d5\u05d9\u05e0\u05e1\u05e0\u05d8 \u05d5\u05d4\u05d2\u05e8\u05d3\u05d9\u05e0\u05d9\u05dd",
    "Slovakia": "\u05e1\u05dc\u05d5\u05d1\u05e7\u05d9\u05d4",
    "Georgia": "\u05d2\u05d0\u05d5\u05e8\u05d2\u05d9\u05d4",
    "Lithuania": "\u05dc\u05d9\u05d8\u05d0",
    "Isle of Man": "\u05d4\u05d0\u05d9 \u05de\u05d0\u05df",
    "Uzbekistan": "\u05d0\u05d5\u05d6\u05d1\u05e7\u05d9\u05e1\u05d8\u05df",
    "Jersey": "\u05d2'\u05e8\u05d6\u05d9",
    "Latvia": "\u05dc\u05d8\u05d1\u05d9\u05d4",
    "Uganda": "\u05d0\u05d5\u05d2\u05e0\u05d3\u05d4",
    "Macao": "\u05de\u05e7\u05d0\u05d5",
    "Moldova": "\u05de\u05d5\u05dc\u05d3\u05d5\u05d1\u05d4",
    "Ukraine": "\u05d0\u05d5\u05e7\u05e8\u05d0\u05d9\u05e0\u05d4",
    "Curacao": "\u05e7\u05d5\u05e8\u05d0\u05e1\u05d0\u05d5",
    "Bangladesh": "\u05d1\u05e0\u05d2\u05dc\u05d3\u05e9",
    "Nicaragua": "\u05e0\u05d9\u05e7\u05e8\u05d0\u05d2\u05d5\u05d0\u05d4",
    "Slovenia": "\u05e1\u05dc\u05d5\u05d1\u05e0\u05d9\u05d4",
    "Middle East and North Africa": "\u05d4\u05de\u05d6\u05e8\u05d7 \u05d4\u05ea\u05d9\u05db\u05d5\u05df \u05d5\u05e6\u05e4\u05d5\u05df \u05d0\u05e4\u05e8\u05d9\u05e7\u05d4",
    "Azerbaijan": "\u05d0\u05d6\u05e8\u05d1\u05d9\u05d9\u05d2'\u05df",
    "Senegal": "\u05e1\u05e0\u05d2\u05dc",
    "Kazakhstan": "\u05e7\u05d6\u05d7\u05e1\u05d8\u05df",
    "Bonaire, saint Eustatius and Saba": "\u05d1\u05d5\u05e0\u05d9\u05d9\u05e8",
    "Estonia": "\u05d0\u05e1\u05d8\u05d5\u05e0\u05d9\u05d4",
    "Cambodia": "\u05e7\u05de\u05d1\u05d5\u05d3\u05d9\u05d4",
    "Paraguay": "\u05e4\u05e8\u05d0\u05d2\u05d5\u05d5\u05d0\u05d9",
    "Armenia": "\u05d0\u05e8\u05de\u05e0\u05d9\u05d4",
    "Monaco": "\u05de\u05d5\u05e0\u05e7\u05d5",
    "Anguilla": "\u05d0\u05e0\u05d2\u05d5\u05d5\u05d9\u05dc\u05d4",
    "Ivory Coast": "\u05d7\u05d5\u05e3 \u05d4\u05e9\u05e0\u05d4\u05d1",
    "Mauritania": "\u05de\u05d0\u05d5\u05e8\u05d9\u05d8\u05e0\u05d9\u05d4",
    "Martinique": "\u05de\u05e8\u05d8\u05d9\u05e0\u05d9\u05e7",
    "Zambia": "\u05d6\u05de\u05d1\u05d9\u05d4",
    "Botswana": "\u05d1\u05d5\u05d8\u05e1\u05d5\u05d0\u05e0\u05d4",
    "Saint Kitts And Nevis": "\u05e1\u05e0\u05d8 \u05e7\u05d9\u05d8\u05e1 \u05d5\u05e0\u05d5\u05d5\u05d9\u05e1",
    "Andorra": "\u05d0\u05e0\u05d3\u05d5\u05e8\u05d4",
    "Madagascar": "\u05de\u05d3\u05d2\u05e1\u05e7\u05e8",
    "Luxembourg": "\u05dc\u05d5\u05e7\u05e1\u05de\u05d1\u05d5\u05e8\u05d2",
    "Guam": "\u05d2\u05d5\u05d0\u05dd",
    "Rwanda": "\u05e8\u05d5\u05d0\u05e0\u05d3\u05d4",
    "Mongolia": "\u05de\u05d5\u05e0\u05d2\u05d5\u05dc\u05d9\u05d4",
    "Lesotho": "\u05dc\u05e1\u05d5\u05d8\u05d5",
    "Virgin Islands - United States": "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05ea\u05d5\u05dc\u05d4 (\u05d0\u05e8\u05d4\"\u05d1)",
    "Bermuda": "\u05d1\u05e8\u05de\u05d5\u05d3\u05d4",
    "Fiji": "\u05e4\u05d9\u05d2'\u05d9",
    "Reunion": "\u05e8\u05d0\u05d5\u05e0\u05d9\u05d5\u05df",
    "Togo": "\u05d8\u05d5\u05d2\u05d5",
    "Ethiopia": "\u05d0\u05ea\u05d9\u05d5\u05e4\u05d9\u05d4",
    "Guyana": "\u05d2\u05d9\u05d0\u05e0\u05d4",
    "Papua New Guinea": "\u05e4\u05e4\u05d5\u05d0\u05d4 \u05d2\u05d9\u05e0\u05d0\u05d4 \u05d4\u05d7\u05d3\u05e9\u05d4",
    "Greenland": "\u05d2\u05e8\u05d9\u05e0\u05dc\u05e0\u05d3",
    "Liberia": "\u05dc\u05d9\u05d1\u05e8\u05d9\u05d4",
    "Saint Barthelemy": "\u05e1\u05df \u05d1\u05e8\u05ea\u05dc\u05de\u05d9",
    "Benin": "\u05d1\u05e0\u05d9\u05df",
    "Brunei": "\u05d1\u05e8\u05d5\u05e0\u05d9\u05d9",
    "Laos": "\u05dc\u05d0\u05d5\u05e1",
    "Palestine": "\u05e4\u05dc\u05e1\u05d8\u05d9\u05df",
    "Kyrgyzstan": "\u05e7\u05d9\u05e8\u05d2\u05d9\u05d6\u05e1\u05d8\u05df",
    "Guadeloupe": "\u05d2\u05d5\u05d5\u05d0\u05d3\u05dc\u05d5\u05e4",
    "Seychelles": "\u05d0\u05d9\u05d9 \u05e1\u05d9\u05d9\u05e9\u05dc",
    "Montserrat": "\u05de\u05d5\u05e0\u05e1\u05e8\u05d0\u05d8",
    "Swaziland": "\u05d0\u05e1\u05d5\u05d5\u05d0\u05d8\u05d9\u05e0\u05d9",
    "Congo-the Democratic Republic of the": "\u05d4\u05e8\u05e4\u05d5\u05d1\u05dc\u05d9\u05e7\u05d4 \u05d4\u05d3\u05de\u05d5\u05e7\u05e8\u05d8\u05d9\u05ea \u05e9\u05dc \u05e7\u05d5\u05e0\u05d2\u05d5",
    "Faroe Islands": "\u05d0\u05d9\u05d9 \u05e4\u05d0\u05e8\u05d5",
    "Malawi": "\u05de\u05dc\u05d0\u05d5\u05d5\u05d9",
    "Gibraltar": "\u05d2\u05d9\u05d1\u05e8\u05dc\u05d8\u05e8",
    "Mozambique": "\u05de\u05d5\u05d6\u05de\u05d1\u05d9\u05e7",
    "Tajikistan": "\u05d8\u05d2'\u05d9\u05e7\u05d9\u05e1\u05d8\u05df",
    "Vanuatu": "\u05d5\u05e0\u05d5\u05d0\u05d8\u05d5",
    "Sudan": "\u05e1\u05d5\u05d3\u05df",
    "Aruba": "\u05d0\u05e8\u05d5\u05d1\u05d4",
    "Cuba": "\u05e7\u05d5\u05d1\u05d4",
    "Belarus": "\u05d1\u05dc\u05d0\u05e8\u05d5\u05e1",
    "Central African Republic": "\u05d4\u05e8\u05e4\u05d5\u05d1\u05dc\u05d9\u05e7\u05d4 \u05d4\u05de\u05e8\u05db\u05d6 \u05d0\u05e4\u05e8\u05d9\u05e7\u05d0\u05d9\u05ea",
    "Congo": "\u05e8\u05e4\u05d5\u05d1\u05dc\u05d9\u05e7\u05ea \u05e7\u05d5\u05e0\u05d2\u05d5",
    "Samoa": "\u05e1\u05de\u05d5\u05d0\u05d4",
    "Cameroon": "\u05e7\u05de\u05e8\u05d5\u05df",
    "Burkina Faso": "\u05d1\u05d5\u05e8\u05e7\u05d9\u05e0\u05d4 \u05e4\u05d0\u05e1\u05d5",
    "Guinea-Bissau": "\u05d2\u05d9\u05e0\u05d0\u05d4 \u05d1\u05d9\u05e1\u05d0\u05d5",
    "Niger": "\u05e0\u05d9\u05d2'\u05e8",
    "Liechtenstein": "\u05dc\u05d9\u05db\u05d8\u05e0\u05e9\u05d8\u05d9\u05d9\u05df",
    "Mali": "\u05de\u05d0\u05dc\u05d9",
    "Iran-Islamic Republic of": "\u05d0\u05d9\u05e8\u05d0\u05df",
    "Chad": "\u05e6'\u05d0\u05d3",
    "Vatican City": "\u05d5\u05ea\u05d9\u05e7\u05df",
    "French Guiana": "\u05d2\u05d9\u05d0\u05e0\u05d4 \u05d4\u05e6\u05e8\u05e4\u05ea\u05d9\u05ea",
    "Guinea": "\u05d2\u05d9\u05e0\u05d0\u05d4",
    "Gabon": "\u05d2\u05d0\u05d1\u05d5\u05df",
    "Nauru": "\u05e0\u05d0\u05d5\u05e8\u05d5",
    "Mayotte": "\u05de\u05d0\u05d9\u05d5\u05d8",
    "Tonga": "\u05d8\u05d5\u05e0\u05d2\u05d4",
    "Haiti": "\u05d4\u05d0\u05d9\u05d8\u05d9",
    "Puerto Rico": "\u05e4\u05d5\u05d0\u05e8\u05d8\u05d5 \u05e8\u05d9\u05e7\u05d5",
    # Regions (country-bundles collection)
    "Caribbean": "\u05e7\u05e8\u05d9\u05d1\u05d9\u05d9\u05dd",
    "South America": "\u05d3\u05e8\u05d5\u05dd \u05d0\u05de\u05e8\u05d9\u05e7\u05d4",
    "EU & USA": "\u05d0\u05d9\u05e8\u05d5\u05e4\u05d4 \u05d5\u05d0\u05e8\u05d4\"\u05d1",
    "Portugal and Spain": "\u05e4\u05d5\u05e8\u05d8\u05d5\u05d2\u05dc \u05d5\u05e1\u05e4\u05e8\u05d3",
    "CENAM": "\u05d0\u05de\u05e8\u05d9\u05e7\u05d4 \u05d4\u05de\u05e8\u05db\u05d6\u05d9\u05ea",
    "Balkans": "\u05d4\u05d1\u05dc\u05e7\u05df",
    "CIS": "\u05d7\u05d1\u05e8 \u05d4\u05de\u05d3\u05d9\u05e0\u05d5\u05ea",
    "Middle East Lite": "\u05d4\u05de\u05d6\u05e8\u05d7 \u05d4\u05ea\u05d9\u05db\u05d5\u05df \u05dc\u05d9\u05d9\u05d8",
    "Europe Lite": "\u05d0\u05d9\u05e8\u05d5\u05e4\u05d4 \u05dc\u05d9\u05d9\u05d8",
    # Regions (regional-bundles collection)
    # The store renamed "EU+" to "Europe" (37 areas) and the scraper dropped it
    # silently until the API comparison of 2026-12-15 found it; both keys map to
    # the label the history was kept under.
    "Europe": "\u05d0\u05d9\u05e8\u05d5\u05e4\u05d4+",
    "EU+": "\u05d0\u05d9\u05e8\u05d5\u05e4\u05d4+",
    "Oceania": "\u05d0\u05d5\u05e7\u05d9\u05d0\u05e0\u05d9\u05d4",
    "Aaland Islands": "\u05d0\u05d9\u05d9 \u05d0\u05d5\u05dc\u05e0\u05d3",
    "North America": "\u05e6\u05e4\u05d5\u05df \u05d0\u05de\u05e8\u05d9\u05e7\u05d4",
    "Middle East": "\u05d4\u05de\u05d6\u05e8\u05d7 \u05d4\u05ea\u05d9\u05db\u05d5\u05df",
    "Asia": "\u05d0\u05e1\u05d9\u05d4",
    "Global": "\u05d2\u05dc\u05d5\u05d1\u05dc\u05d9",
    "Africa": "\u05d0\u05e4\u05e8\u05d9\u05e7\u05d4",
}


# English product title -> Shopify product handle (breezesim.com/products/<handle>).
# Used by app.py to build per-destination affiliate deep-links (/go/breez?dest=...)
# with the UpPromote sca_ref param (Breeze confirmed 2026-12-15: product URL + sca_ref).
# GENERATED 2026-12-15 from the `link` field of the official API (/v1/products): the
# old hand-kept map had 136 of 203 handles that no longer matched the store's links.
# Regenerate from a fresh API pull when Breeze changes its catalog.
BREEZ_EN_TO_HANDLE = {
    "Aaland Islands": "esim-aaland-islands",
    "Africa": "esim-africa",
    "Albania": "esim_albania",
    "Algeria": "esim-algeria",
    "Andorra": "esim-andorra",
    "Anguilla": "esim-anguilla",
    "Antigua And Barbuda": "esim-antigua-and-barbuda",
    "Argentina": "esim-argentina",
    "Armenia": "esim-armenia",
    "Aruba": "esim-aruba",
    "Asia": "esim-asia",
    "Australia": "esim-australia",
    "Austria": "esim-austria",
    "Azerbaijan": "esim-azerbaijan",
    "Bahamas": "esim-bahamas",
    "Bahrain": "esim-bahrain",
    "Balkans": "esim-balkans",
    "Bangladesh": "esim-bangladesh",
    "Barbados": "esim-barbados",
    "Belarus": "esim-belarus",
    "Belgium": "esim-belgium",
    "Benin": "esim-benin",
    "Bermuda": "esim-bermuda",
    "Bolivia": "esim-bolivia",
    "Bonaire, saint Eustatius and Saba": "esim-bonaire-saint-eustatius-and-saba",
    "Bosnia And Herzegovina": "esim-bosnia-and-herzegovina",
    "Botswana": "esim-botswana",
    "Brazil": "esim-brazil",
    "Brunei": "esim-brunei",
    "Bulgaria": "esim-bulgaria",
    "Burkina Faso": "esim-burkina-faso",
    "CENAM": "esim-cenam",
    "CIS": "esim-cis-region",
    "Cambodia": "esim-cambodia",
    "Cameroon": "esim-cameroon",
    "Canada": "esim-canada",
    "Canary Islands": "esim-canary-islands",
    "Cape Verde": "esim-cape-verde",
    "Caribbean": "esim-caribbean",
    "Cayman Islands": "esim-cayman-islands",
    "Central African Republic": "esim-central-african-republic",
    "Chad": "esim-chad",
    "Chile": "esim-chile",
    "China": "esim-china",
    "Colombia": "esim-colombia",
    "Congo": "esim-congo",
    "Congo-the Democratic Republic of the": "esim-congo-democratic-republic-of-the",
    "Costa Rica": "esim-costa-rica",
    "Croatia": "esim-croatia",
    "Cuba": "esim-cuba",
    "Curacao": "esim-curacao",
    "Cyprus": "esim-cyprus",
    "Czech Republic": "esim-czech-republic",
    "Denmark": "esim-denmark",
    "Dominica": "esim-dominica",
    "Dominican Republic": "esim-dominican-republic",
    "Ecuador": "esim-ecuador",
    "Egypt": "esim-egypt",
    "El Salvador": "esim-el-salvador",
    "Estonia": "esim-estonia",
    "Ethiopia": "esim-ethiopia",
    "Europe": "esim-europe",
    "Europe Lite": "esim-europe-lite",
    "Faroe Islands": "esim-faroe-islands",
    "Fiji": "esim-fiji",
    "Finland": "esim-finland",
    "France": "esim-france",
    "French Guiana": "esim-french-guiana",
    "Gabon": "esim-gabon",
    "Georgia": "esim-georgia",
    "Germany": "esim-germany",
    "Ghana": "esim-ghana",
    "Gibraltar": "esim-gibraltar",
    "Global": "esim-global",
    "Greece": "esim-greece",
    "Greenland": "esim-greenland",
    "Grenada": "esim-grenada",
    "Guadeloupe": "esim-guadeloupe",
    "Guam": "esim-guam",
    "Guatemala": "esim-guatemala",
    "Guernsey": "esim-guernsey",
    "Guinea": "esim-guinea",
    "Guinea-Bissau": "esim-guinea-bissau",
    "Guyana": "esim-guyana",
    "Haiti": "esim-haiti",
    "Hawaii": "esim-hawaii",
    "Honduras": "esim-honduras",
    "Hong Kong": "esim-hong-kong",
    "Hungary": "esim-hungary",
    "Iceland": "esim-iceland",
    "India": "esim-india",
    "Indonesia": "esim-indonesia",
    "Iran-Islamic Republic of": "esim-iran",
    "Ireland": "esim-ireland",
    "Isle of Man": "esim-isle-of-man",
    "Israel": "esim-israel",
    "Italy": "esim-italy",
    "Ivory Coast": "esim-ivory-coast",
    "Jamaica": "esim-jamaica",
    "Japan": "esim-japan",
    "Jersey": "esim-jersey",
    "Jordan": "esim-jordan",
    "Kazakhstan": "esim-kazakhstan",
    "Kenya": "esim-kenya",
    "Korea Republic of": "esim-south-korea",
    "Kyrgyzstan": "esim-kyrgyzstan",
    "Laos": "esim-laos",
    "Latvia": "esim-latvia",
    "Lesotho": "esim-lesotho",
    "Liberia": "esim-liberia",
    "Liechtenstein": "esim-liechtenstein",
    "Lithuania": "esim-lithuania",
    "Luxembourg": "esim-luxembourg",
    "Madagascar": "esim-madagascar",
    "Malawi": "esim-malawi",
    "Malaysia": "esim-malaysia",
    "Mali": "esim-mali",
    "Malta": "esim-malta",
    "Martinique": "esim-martinique",
    "Mauritania": "esim-mauritania",
    "Mauritius": "esim-mauritius",
    "Mayotte": "esim-mayotte",
    "Mexico": "esim-mexico",
    "Middle East": "esim-middle-east",
    "Middle East and North Africa": "esim-middle-east-and-north-africa",
    "Moldova": "esim-moldova",
    "Monaco": "esim-monaco",
    "Mongolia": "esim-mongolia",
    "Montenegro": "esim-montenegro",
    "Montserrat": "esim-montserrat",
    "Morocco": "esim-morocco",
    "Mozambique": "esim-mozambique",
    "Namibia": "esim-namibia",
    "Nauru": "esim-nauru",
    "Netherlands": "esim-netherlands",
    "Netherlands Antilles": "esim-netherlands-antilles",
    "New Zealand": "esim-new-zealand",
    "Nicaragua": "esim-nicaragua",
    "Niger": "esim-niger",
    "Nigeria": "esim-nigeria",
    "North America": "esim-north-america",
    "North Macedonia": "esim-north-macedonia",
    "Northern Cyprus": "esim-northern-cyprus",
    "Norway": "esim-norway",
    "Oceania": "esim-oceania",
    "Oman": "esim-oman",
    "Pakistan": "esim-pakistan",
    "Palestine": "esim-palestine",
    "Panama": "esim-panama",
    "Papua New Guinea": "esim-papua-new-guinea",
    "Paraguay": "esim-paraguay",
    "Peru": "esim-peru",
    "Philippines": "esim-philippines",
    "Poland": "esim-poland",
    "Portugal": "esim-portugal",
    "Puerto Rico": "esim-puerto-rico",
    "Qatar": "esim-qatar",
    "Reunion": "esim-reunion",
    "Romania": "esim-romania",
    "Russian Federation": "esim-russia",
    "Rwanda": "esim-rwanda",
    "Saint Barthelemy": "esim-saint-barthelemy",
    "Saint Kitts And Nevis": "esim-saint-kitts-and-nevis",
    "Saint Lucia": "esim-saint-lucia",
    "Saint Martin": "esim-saint-martin",
    "Saint Vincent And The Grenadines": "esim-saint-vincent-and-the-grenadines",
    "Samoa": "esim-samoa",
    "Saudi Arabia": "esim-saudi-arabia",
    "Senegal": "esim-senegal",
    "Serbia": "esim-serbia",
    "Seychelles": "esim-seychelles",
    "Singapore": "esim-singapore",
    "Slovakia": "esim-slovakia",
    "Slovenia": "esim-slovenia",
    "South Africa": "esim-south-africa",
    "South America": "esim-south-america",
    "Spain": "esim-spain",
    "Sri Lanka": "esim-sri-lanka",
    "Sudan": "esim-sudan",
    "Suriname": "esim-suriname",
    "Swaziland": "esim-eswatini-swaziland",
    "Sweden": "esim-sweden",
    "Switzerland": "esim-switzerland",
    "Taiwan-Province of China": "esim-taiwan",
    "Tajikistan": "esim-tajikistan",
    "Tanzania, United Republic of": "esim-tanzania",
    "Thailand": "esim-thailand",
    "Togo": "esim-togo",
    "Tonga": "esim-tonga",
    "Trinidad And Tobago": "esim-trinidad-and-tobago",
    "Tunisia": "esim-tunisia",
    "Turkey": "esim-turkey",
    "Turks And Caicos Islands": "esim-turks-and-caicos-islands",
    "Uganda": "esim-uganda",
    "Ukraine": "esim-ukraine",
    "United Arab Emirates": "esim-united-arab-emirates",
    "United Kingdom": "esim-united-kingdom",
    "United States of America": "esim-usa",
    "Uruguay": "esim-uruguay",
    "Uzbekistan": "esim-uzbekistan",
    "Vanuatu": "esim-vanuatu",
    "Vatican City": "esim-vatican-city",
    "VietNam": "esim-vietnam",
    "Virgin Islands - British": "esim-british-virgin-islands",
    "Virgin Islands - United States": "esim-virgin-islands-us",
    "Zambia": "esim-zambia",
}


# Hebrew destination -> Shopify handle, composed from the two maps above so the
# /go/breez deep-link layer can key on the canonical Hebrew ?dest= value.
BREEZ_HEB_TO_HANDLE = {
    BREEZ_EN_TO_HEBREW[_en]: _h
    for _en, _h in BREEZ_EN_TO_HANDLE.items()
    if _en in BREEZ_EN_TO_HEBREW
}


BREEZ_API_URL = "https://api.breezesim.com/v1/products"
BREEZ_API_PAGE_SIZE = 100   # the API's maximum
BREEZ_API_MAX_PAGES = 200   # runaway guard (the catalog is ~33 pages)
# Until this date a failed API run falls back to the Shopify cache that
# shopify_catalog.collect() still gathers. After it: drop the fallback below,
# breez_country / breez_regional from shopify_catalog.SOURCES / ORDER, and
# breez_global from scraper_fixtures.NO_LIVE_DRIFT.
BREEZ_SHOPIFY_FALLBACK_UNTIL = "2026-12-29"


def _breez_api_key():
    """The organisation key Breeze issued on 2026-12-15 (config.json
    `breez_api_key`, or the BREEZ_API_KEY env var). Empty when unset: the
    request is still sent, gets a 401, and the scrape takes the fallback."""
    import json as _json
    import os as _os
    key = (_os.environ.get("BREEZ_API_KEY") or "").strip()
    if key:
        return key
    path = _os.path.join(_os.path.dirname(_os.path.abspath(core.__file__)), "config.json")
    try:
        with open(path, encoding="utf-8") as f:
            return (_json.load(f).get("breez_api_key") or "").strip()
    except (OSError, ValueError):
        return ""


def _breez_api_products():
    """Whole catalog from the official Breeze Affiliate API, or None.

    One item per Shopify variant: planName (= the store's product title), sku,
    link, prices{USD, ILS, ...}, coverages. Breeze: no rate limit, prices are
    the live store's, catalog changes about monthly. All pages or nothing - a
    partial catalog would look like a complete, smaller one.
    """
    import requests  # module attribute lookup, so the fixture harness can patch it
    headers = {"Authorization": _breez_api_key(), "Accept": "application/json"}
    products, page, total = [], 1, None
    while page <= BREEZ_API_MAX_PAGES:
        try:
            r = requests.get(BREEZ_API_URL, params={"limit": BREEZ_API_PAGE_SIZE, "currentPage": page},
                             headers=headers, timeout=60)
        except Exception as e:
            logger.warning(f"Breez API: page {page} failed: {e}")
            return None
        if r.status_code != 200:
            logger.warning(f"Breez API: page {page} HTTP {r.status_code}")
            return None
        try:
            data = r.json()
        except ValueError:
            logger.warning(f"Breez API: page {page} is not JSON")
            return None
        products.extend(data.get("products") or [])
        pg = data.get("pagination") or {}
        total = pg.get("totalItems", total)
        if page >= int(pg.get("totalPages") or 0):
            break
        page += 1
    if not products or (total and len(products) < int(total)):
        logger.warning(f"Breez API: incomplete catalog ({len(products)} of {total})")
        return None
    return products


def _breez_api_as_shopify(items):
    """API items -> the {title, variants: [{sku, price, available}]} shape the
    Shopify path produces, so both sources build identical plan rows."""
    out = []
    for p in items:
        usd = (p.get("prices") or {}).get("USD")
        if not p.get("sku") or usd in (None, ""):
            continue  # gift cards have no sku
        out.append({"title": p.get("planName", ""),
                    "variants": [{"sku": p["sku"], "price": usd, "available": True}]})
    return out


def scrape_breez_global(_page=None, usd_rate=None):
    """Scrape Breeze eSIM global plans from the official Affiliate API
    (since 2026-12-15), with the Shopify cache as a temporary fallback.

    The API returned exactly the 3,121 plan names the Shopify path stored, at
    identical USD prices, so the switch logged no new/removed/price events.

    Prices are taken in USD and converted to ILS with usd_rate. Do NOT switch
    to the API's ILS price (or Shopify's `currency=ILS`): every stored row has
    a USD original_price, and the ILS figure follows the shop's FX rounding,
    which once made the whole catalog "change price" by ±1 ₪ a day
    (~700 phantom price_change events/day, fixed 2026-07-26).
    """
    import re as _re

    if usd_rate is None:
        usd_rate = core._get_usd_to_ils()
    all_plans = []
    seen_names = set()

    def _parse_sku(sku):
        m = _re.match(r'^(?:esimd|2025h2)_(\w+)_(\d+)D_', sku)
        if not m:
            return None, None
        data_part, days = m.group(1), int(m.group(2))
        if data_part == 'ULE':
            return None, days
        gb_m = _re.match(r'^(\d+)GB$', data_part)
        if gb_m:
            return int(gb_m.group(1)), days
        return None, None

    def _fetch_products(key):
        # No request to the shop from inside the scrape: Shopify allows our client
        # about one listing request every ~20 minutes, so the two collections are
        # gathered ahead of time by shopify_catalog.collect() and read from its cache.
        import shopify_catalog
        try:
            return shopify_catalog.products(key)
        except shopify_catalog.RateLimited:
            return None

    try:
        api_items = _breez_api_products()
        if api_items is not None:
            products = _breez_api_as_shopify(api_items)
            logger.info(f"Breez: {len(api_items)} catalog items from the API")
        else:
            # Temporary fallback, see BREEZ_SHOPIFY_FALLBACK_UNTIL
            country_products = _fetch_products("breez_country")
            regional_products = _fetch_products("breez_regional")
            if not country_products or not regional_products:
                # Both or nothing: half a catalog would look like a complete, smaller one
                logger.warning(
                    "Breez: API failed and no fresh catalog in the Shopify cache "
                    f"(country={'ok' if country_products else 'missing'}, "
                    f"regional={'ok' if regional_products else 'missing'}) - no plans this run")
                return []
            logger.warning(
                f"Breez: API failed - using the Shopify cache ({len(country_products)} country, "
                f"{len(regional_products)} regional products)")
            products = country_products + regional_products

        for product in products:
            title = product.get("title", "")
            heb_name = BREEZ_EN_TO_HEBREW.get(title)
            if not heb_name:
                continue

            for variant in product.get("variants", []):
                if not variant.get("available", True):
                    continue
                sku = variant.get("sku", "")
                data_gb, days = _parse_sku(sku)
                if days is None:
                    continue
                try:
                    usd = float(variant.get("price", 0))
                except (ValueError, TypeError):
                    continue
                if usd <= 0:
                    continue

                gb_str = (f"{int(data_gb)}GB" if data_gb is not None
                          else "\u05dc\u05dc\u05d0 \u05d4\u05d2\u05d1\u05dc\u05d4")
                day_word = "\u05d9\u05d5\u05dd" if days == 1 else "\u05d9\u05de\u05d9\u05dd"
                plan_name = f"{heb_name} \u2013 {gb_str} \u2013 {days} {day_word}"

                if plan_name in seen_names:
                    continue
                seen_names.add(plan_name)

                all_plans.append(core._make_global_plan(
                    "breez", plan_name, usd * usd_rate, "USD", usd,
                    data_gb=data_gb, days=days, esim=True, extras=[heb_name],
                ))

        logger.info(f"Breez total: {len(all_plans)} plans")
    except Exception as e:
        logger.error(f"Breez global failed: {e}", exc_info=True)

    return all_plans
