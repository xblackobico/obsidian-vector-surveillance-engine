from urllib.parse import quote, urlparse
import re

TICKER_DOMAINS = {
    'AAPL':'apple.com','MSFT':'microsoft.com','NVDA':'nvidia.com','AMD':'amd.com','AMZN':'amazon.com','META':'meta.com',
    'GOOGL':'google.com','GOOG':'google.com','TSLA':'tesla.com','NFLX':'netflix.com','PLTR':'palantir.com','SMCI':'supermicro.com',
    'TSM':'tsmc.com','INTC':'intel.com','ORCL':'oracle.com','IBM':'ibm.com','CRM':'salesforce.com','AVGO':'broadcom.com',
    'QCOM':'qualcomm.com','ASML':'asml.com','SAP':'sap.com','SONY':'sony.com','SHOP':'shopify.com','PANW':'paloaltonetworks.com','MU':'micron.com'
}
COMMON_SUFFIXES = {'inc','inc.','corp','corporation','group','holdings','holding','limited','ltd','plc','ag','sa','nv','company','co','class','the'}

def _domain_from_url(url: str | None) -> str | None:
    if not url: return None
    try:
        parsed = urlparse(url if '://' in url else f'https://{url}')
        host = (parsed.netloc or parsed.path).lower().split('/')[0].strip()
        return host[4:] if host.startswith('www.') else host or None
    except Exception:
        return None

def _guess_domain(company_name: str | None) -> str | None:
    if not company_name: return None
    cleaned = re.sub(r'[^A-Za-z0-9 ]+', ' ', company_name).lower()
    tokens = [t for t in cleaned.split() if t and t not in COMMON_SUFFIXES]
    if not tokens: return None
    base = ''.join(tokens[:2]) if len(tokens[0]) <= 3 and len(tokens) > 1 else tokens[0]
    if len(base) < 4: return None
    return f'{base}.com'

def logo_url_for_ticker(ticker: str | None, website_url: str | None = None, company_name: str | None = None) -> str | None:
    domain = _domain_from_url(website_url) if website_url else None
    if domain:
        return f'https://logo.clearbit.com/{quote(domain)}'
    if ticker and str(ticker).upper() in TICKER_DOMAINS:
        return f'https://logo.clearbit.com/{quote(TICKER_DOMAINS[str(ticker).upper()])}'
    guessed = _guess_domain(company_name)
    return f'https://logo.clearbit.com/{quote(guessed)}' if guessed else None
