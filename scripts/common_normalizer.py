import re

CANONICAL_STATES = {
    "ANDAMANANDNICOBARISLANDS": "Andaman & Nicobar Islands",
    "ANDAMANANDNICOBAR": "Andaman & Nicobar Islands",
    "ANISLANDS": "Andaman & Nicobar Islands",
    "AANDNISLANDS": "Andaman & Nicobar Islands",
    "ANDAMANANDNISLAND": "Andaman & Nicobar Islands",
    "ANDAMANANDNISLANDS": "Andaman & Nicobar Islands",
    "ANDAMANANDNICOABARISLANDS": "Andaman & Nicobar Islands",
    "ANDHRAPRADESH": "Andhra Pradesh",
    "ARUNACHALPRADESH": "Arunachal Pradesh",
    "ASSAM": "Assam",
    "BIHAR": "Bihar",
    "CHANDIGARH": "Chandigarh",
    "CHHATTISGARH": "Chhattisgarh",
    "DNHAVELIANDDAMANDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "DNHAVELIDAMANDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "DADRAANDNAGARHAVELIANDDAMANANDDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU": "Dadra & Nagar Haveli and Daman & Diu",
    "THEDADRAANDNAGARHAVELIANDDAMANANDDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "DADRAANDNAGARHAVELIDAMANANDDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "DADRAANDNAGARHAVELI": "Dadra & Nagar Haveli and Daman & Diu",
    "DAMANANDDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "DAMANDIU": "Dadra & Nagar Haveli and Daman & Diu",
    "DELHI": "Delhi",
    "NCTOFDELHI": "Delhi",
    "GOA": "Goa",
    "GUJARAT": "Gujarat",
    "HARYANA": "Haryana",
    "HIMACHALPRADESH": "Himachal Pradesh",
    "JAMMUANDKASHMIR": "Jammu & Kashmir",
    "JAMMUANDKASHMIRUT": "Jammu & Kashmir",
    "JHARKHAND": "Jharkhand",
    "KARNATAKA": "Karnataka",
    "KERALA": "Kerala",
    "LADAKH": "Ladakh",
    "LAKSHADWEEP": "Lakshadweep",
    "MADHYAPRADESH": "Madhya Pradesh",
    "MAHARASHTRA": "Maharashtra",
    "MANIPUR": "Manipur",
    "MEGHALAYA": "Meghalaya",
    "MIZORAM": "Mizoram",
    "NAGALAND": "Nagaland",
    "ODISHA": "Odisha",
    "ORISSA": "Odisha",
    "PUDUCHERRY": "Puducherry",
    "PONDICHERRY": "Puducherry",
    "PUNJAB": "Punjab",
    "RAJASTHAN": "Rajasthan",
    "SIKKIM": "Sikkim",
    "TAMILNADU": "Tamil Nadu",
    "TELANGANA": "Telangana",
    "TRIPURA": "Tripura",
    "UTTARPRADESH": "Uttar Pradesh",
    "UTTARAKHAND": "Uttarakhand",
    "UTTARANCHAL": "Uttarakhand",
    "WESTBENGAL": "West Bengal",
    "ALLINDIA": "All India",
    "INDIA": "All India",
}


def normalize_state_name(raw: str) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    s = raw.replace("\n", " ").strip()
    s = re.sub(r"\*+$", "", s).strip()
    s = re.sub(r"\s*\(UT\)\s*", "", s, flags=re.I)
    s = s.replace("&", " AND ")
    s = re.sub(r"D\s+AND\s+N\s+HAVELI", "DADRA AND NAGAR HAVELI", s, flags=re.I)
    key = re.sub(r"[^A-Z]", "", s.upper())
    return CANONICAL_STATES.get(key, re.sub(r"\s+", " ", raw).strip())


def parse_number(val, default=None):
    if val is None:
        return default
    s = str(val).replace("\n", "").replace(",", "").replace(" ", "").replace("%", "").strip()
    if s in ("", "-", "–", "NA", "N/A", "nan", "None"):
        return default
    try:
        if "." in s:
            return float(s)
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return default
