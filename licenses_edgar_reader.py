#! python3

import time, os, requests, bs4, fitz, pytesseract, textstat, io, re, pandas as pd
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = '/opt/homebrew/bin/tesseract'

headers = {'User-Agent': 'data-fetcher/1.0'}

rate = x

control = re.compile(r"""

    (?:\bquality\b.{0,50}?\bcontrol\w*\b)|(?:\bcontrol\w*\b.{0,75}?\bquality\b)

""", re.IGNORECASE | re.VERBOSE | re.DOTALL)

standards = re.compile(r"""

    (?:\b(?:quality|brand\w*)\b.{0,25}?\b(?:standard\w?|guideline\w?|manual\w?)\b)|(?:\b(?:standard\w?|guideline\w?|manual\w?)\b.{0,25}?\b(?:quality|brand\w*)\b)
    
""", re.IGNORECASE | re.VERBOSE | re.DOTALL)

monitoring = re.compile(r"""

    (?:\b(?:inspect|monitor|approv)\w*\b.{0,75}?\b(?:quality|good\w?|service\w?|material\w?|product\w?)\b)
    |
    (?:\b(?:quality|good\w?|service\w?|material\w?|product\w?)\b.{0,25}?\b(?:inspect|monitor|approv)\w*\b)
    
""", re.IGNORECASE | re.VERBOSE | re.DOTALL)


url = []
n_qc_narrow = []
n_qc = []
qc_yn = []
n_words = []
fk_score = []
full_text = []
    
sample = pd.read_csv('./samples/edgar_license_in/edgar_licensing.csv', low_memory = False, encoding = 'utf-8')
    
for i in range(0, len(sample)):
        
    agr_url = sample.iloc[i, 5]

    try:
        
        time.sleep(rate)
        agr_raw = requests.get(agr_url, headers = headers)
        agr_raw.raise_for_status()

        url.append(agr_url)

        if 'www.sec.gov' in str(agr_url):
            
            agr_content = requests.get(agr_url, headers = headers).text
            agr_soup = bs4.BeautifulSoup(agr_content, 'html.parser')
            agr = agr_soup.find('text').get_text()
            agr = re.sub(r'\n+', ' ', agr)

            match1 = len(control.findall(agr))
            match2 = len(standards.findall(agr))
            match3 = len(monitoring.findall(agr))

            n_qc_narrow.append(match1)
                
            n_qc.append(match1 + match2 + match3)

            qc_yn_present = 1 if (match1 > 0 or match2 > 0 or match3 > 0) else 0
            qc_yn.append(qc_yn_present)

            n_words.append(len(agr.split()))
            fk_score.append(textstat.flesch_kincaid_grade(agr))
            full_text.append(agr)
            
        else:

            n_qc_narrow.append(pd.NA)
            n_qc.append(pd.NA)
            qc_yn.append(pd.NA)
            n_words.append(pd.NA)
            fk_score.append(pd.NA)
            full_text.append(pd.NA)
            
        
    except Exception as e:
        print(f"Error: {e}")
            
        url.append(pd.NA)
        n_qc_narrow.append(pd.NA)
        n_qc.append(pd.NA)
        qc_yn.append(pd.NA)
        n_words.append(pd.NA)
        fk_score.append(pd.NA)
        full_text.append(pd.NA)
            
sample['url'] = url
sample['n_qc_narrow'] = n_qc_narrow
sample['n_qc'] = n_qc
sample['qc_yn'] = qc_yn
sample['n_words'] = n_words
sample['fk_score'] = fk_score
sample['full_text'] = full_text

sample.to_csv('./samples/edgar_license_out/edgar_licensing.csv', index = False)
       
print('done')
